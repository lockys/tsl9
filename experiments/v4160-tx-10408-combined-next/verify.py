#!/usr/bin/env python3
"""Offline combined eight-leaf/TX selected-link probe; outputs only temporary ELFs."""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / 'experiments'

# These pins authenticate only the six direct Python helpers, not their imports.
HELPER_PINS = {
    'v4160-10408-aggregate-audit/diagnostic_compact_fresh.py': '84d669fb20b3a2d6cd2c7ca4d2e4bde119ba435a7e57701cf2cbb34526e44d4f',
    'v4160-tx-selected-overlay-next/verify.py': '8e508961d21da4cb157bef3469e4350de2afd446aff78b1e8a2a30e29bdffdfc',
    'v4160-four-leaf-relax-ab/probe.py': 'cc7894026feb65cffabb2d69a021e8585785d553b6f8cc93c8a8519c00294a2a',
    'v4160-four-leaf-pic-link/probe.py': 'c681b0eb6c9098b31b5d918c9aaa3174ecf6b650a4f2bf7524ad0ef17e4d9d14',
    'v4160-10408-aggregate-audit/audit_saved.py': '5d017ebc55a8c9d7214c5f74af29b8e7848f457a100b02a3f601b772bbc780a5',
    'v4160-four-leaf-pic-aggregate/run-01/tree/src/native/tx_candidate/postpass/elf32.py': '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
}

def load_helper(path, pin):
    need(isinstance(pin, str) and re.fullmatch(r'[0-9a-f]{64}', pin), 'missing helper pin: ' + str(path))
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == pin, 'helper pin: ' + str(path))
    namespace = {'__name__': '<run_path>', '__file__': str(path), '__cached__': None,
                 '__package__': '', '__loader__': None, '__spec__': None}
    exec(compile(data, str(path), 'exec'), namespace)
    return namespace

def direct_helper(path):
    path = Path(path)
    try:
        key = path.relative_to(EXP).as_posix()
    except ValueError:
        raise ValueError('unrecognized helper path: ' + str(path))
    return load_helper(path, HELPER_PINS.get(key))

def need(ok, message):
    if not ok:
        raise ValueError(message)

def check_object_pins(root, obj, pins):
    expected = {stage + '-' + mode for stage in ('unplaced', 'candidate-aliases') for mode in ('c', 'cpp')}
    need(set(pins) == expected, 'eight object pin inventory')
    for name, pin in pins.items():
        path = obj(root, name)
        need(hashlib.sha256(path.read_bytes()).hexdigest() == pin, 'object pin: eight/' + name + ' (' + str(path) + ')')


@contextmanager
def snapshot_objects(root, obj, pins, destination):
    expected = {stage + '-' + mode for stage in ('unplaced', 'candidate-aliases') for mode in ('c', 'cpp')}
    need(set(pins) == expected, 'eight object pin inventory')
    for name, pin in pins.items():
        original = obj(root, name)
        data = original.read_bytes()
        need(hashlib.sha256(data).hexdigest() == pin, 'object pin: eight/' + name + ' (' + str(original) + ')')
        copy = obj(destination, name)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(data)
        print(f'eight/{name}: original: {original}; snapshot: {copy}', flush=True)
    check_object_pins(destination, obj, pins)
    try:
        yield destination
    finally:
        check_object_pins(destination, obj, pins)


def check_placement(snapshot, selected):
    expected = {name: ('.output_' + str(i), start, end - start)
                for i, (start, end, name) in enumerate(selected)}
    need(len(expected) == len(selected) and set(snapshot) == set(expected), 'selected output coverage mismatch')
    for name, placement in expected.items():
        need(snapshot[name][:3] == placement, 'selected output placement mismatch: ' + name)


JAL_SITES = [
    ('.text.tsl9_state_leaf_entry_b082', 4, 0xa968),
    ('.text.tsl9_callback_flow_block_13414', 20, 0xa968),
    ('.text.tsl9_runtime_service_links_block_e0f0', 0, 0xa968),
    ('.text.tsl9_events_13a48', 4, 0xb3e4),
    ('.text.tsl9_events_139ea', 0, 0xb3ee),
    ('.text.tsl9_events_139fe', 4, 0xb3f8),
    ('.text.tsl9_events_139a6', 4, 0x10408),
    ('.text.tsl9_events_139d6', 6, 0xd754),
    ('.text.tsl9_events_1391a', 2, 0xd190),
    ('.text.tsl9_events_138ce', 2, 0xf992),
    ('.text.tsl9_callback_flow_block_134f0', 12, 0xf992),
    ('.text.tsl9_record_dispatch_block_1609a', 0, 0xf992),
]

def check_jals(snapshot):
    for name, off, target in JAL_SITES:
        need(name in snapshot, 'JAL section missing ' + name)
        _, start, size, data = snapshot[name]
        need(off + 4 <= size and off + 4 <= len(data), 'JAL truncated ' + name)
        ins = int.from_bytes(data[off:off+4], 'little')
        need(ins & 127 == 0x6f, 'JAL opcode ' + name)
        need((ins >> 7) & 31 == 1, 'JAL rd ' + name)
        imm = ((ins >> 31) << 20) | (((ins >> 12) & 255) << 12) | (((ins >> 20) & 1) << 11) | (((ins >> 21) & 1023) << 1)
        if imm & (1 << 20): imm -= 1 << 21
        need(start + off + imm == target, 'JAL target ' + name)

def check_gp(linked, gp_status):
    need(gp_status(linked.symbols) == 'verified', 'gp symbol')


def check_ram(snapshot, owner, decode):
    need(owner in snapshot, 'TX RAM section missing')
    _, start, size, data = snapshot[owner]
    need(start == 0x8a56 and size == 280 and len(data) == size, 'TX RAM section placement')
    offset = 0x8ad6 - start
    need(decode(data[offset:offset + 8], start + offset) == 0x2000b18c, 'TX RAM address mismatch')


def check_symbols(base, linked, section_name, names):
    section = linked.byname.get(section_name)
    need(section is not None and section['address'] == 0x8a56 and section['size'] == 280, 'replacement ownership section mismatch')
    for name in names:
        old = [s for s in base.symbols if s['name'] == name]
        new = [s for s in linked.symbols if s['name'] == name]
        need(len(old) == len(new) == 1 and all(old[0][k] == new[0][k] for k in ('value', 'size', 'info', 'other')), 'symbol metadata changed: ' + name)
        need(new[0]['index'] == section['index'] and 0 <= new[0]['value'] - section['address'] < section['size'], 'symbol owner changed: ' + name)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--tool-dir', type=Path, required=True)
    p.add_argument('--eight-run', type=Path, help='eight-leaf run root (default: historic pinned run)')
    args = p.parse_args()
    def tool(name):
        exe = args.tool_dir / (name + '.exe')
        return exe if exe.is_file() else args.tool_dir / name
    def run(cmd, check=True):
        r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
        if check and r.returncode:
            raise ValueError('command failed: ' + ' '.join(map(str, cmd)) + '\n' + r.stderr[-4000:])
        return r
    diag = direct_helper(EXP / 'v4160-10408-aggregate-audit/diagnostic_compact_fresh.py')
    tx = direct_helper(EXP / 'v4160-tx-selected-overlay-next/verify.py')
    ab = direct_helper(EXP / 'v4160-four-leaf-relax-ab/probe.py')
    base = direct_helper(EXP / 'v4160-four-leaf-pic-link/probe.py')
    audit = direct_helper(EXP / 'v4160-10408-aggregate-audit/audit_saved.py')
    ELF = direct_helper(diag['FOUR'] / 'tree/src/native/tx_candidate/postpass/elf32.py')['ELF']
    for path, pin in diag['PINS'].items():
        if path in HELPER_PINS:
            need(pin == HELPER_PINS[path], 'dependency pin: ' + path)
        else:
            need(diag['sha']((EXP / path).read_bytes()) == pin, 'dependency pin: ' + path)
    eight_run = (args.eight_run if args.eight_run is not None else diag['EIGHT_RUN']).resolve()
    print('eight-leaf input root: ' + str(eight_run), flush=True)
    for label, root in [('four', diag['FOUR']), ('seven', diag['SEVEN_RUN'])]:
        for name, pin in diag['OBJECTS'][label].items():
            need(diag['sha'](diag['obj'](root, name).read_bytes()) == pin, 'object pin: ' + label + '/' + name)
    image = tx['IMAGE'].read_bytes()
    need(len(image) == 76800 and hashlib.sha256(image).hexdigest() == tx['SHA'], 'BIN identity')
    mapping = json.loads((diag['FOUR'] / 'tree/src/compact-layout.json').read_text())
    witness = dict(base['W'], address_witness=0x200040e8, load_witness=0x20004115,
                   d754_witness=0x200040fc, tsl9_witness_10408=0x20004052)
    witness.update(tx['WITNESSES'])
    source = (EXP / 'v4160-tx-selected-overlay-next/tx.c').read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='combined-selected-') as td, \
            snapshot_objects(eight_run, diag['obj'], diag['OBJECTS']['eight'], Path(td) / 'eight') as eight_snapshot:
        d = Path(td)
        for mode, language, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
            obj = diag['obj'](eight_snapshot, 'candidate-aliases-' + mode)
            print(f'{mode}: input object: {obj}', flush=True)
            for stage in ('unplaced', 'candidate-aliases'):
                audit['check'](ELF(diag['obj'](eight_snapshot, stage+'-'+mode)), ELF(diag['obj'](diag['SEVEN_RUN'], stage+'-'+mode)), stage == 'candidate-aliases')
            original = ELF(obj)
            selected = []
            for s in ELF(diag['obj'](diag['FOUR'], 'candidate-aliases-'+mode)).sections:
                if not (s['flags'] & 2 and s['size']) or s['type'] == 8 or s['name'] in mapping['exclude_sections']:
                    continue
                m = re.search(r'_([0-9a-f]+)$', s['name'])
                start = mapping['exceptions'].get(s['name'], int(m[1], 16) if m else None)
                if start is None or not 0x8000 <= start < start+s['size'] <= 0x1ac00:
                    continue
                end = start+s['size']
                need(all(end <= lo or start >= hi for lo,hi in ((0x14056,0x14c8a),(0x1a69c,0x1a6a0))), 'excluded range')
                need(re.fullmatch(r'[.A-Za-z0-9_]+', s['name']), 'section name')
                selected.append((start,end,s['name']))
            selected.sort()
            need(len(selected)==6266 and sum(b-a for a,b,_ in selected)==73672 and len({n for _,_,n in selected})==6266 and all(b<=c for (_,b,_),(c,_,_) in zip(selected,selected[1:])), 'coverage')
            owner = tx['OWNER']; names = tx['NAMES']
            need(owner in original.byname and original.byname[owner]['size']==280, 'TX owner')
            idx = original.byname[owner]['index']
            refs = [r for r in original.relocations if r['symbol']['index']==idx and r['owner']!=owner]
            need(len(refs)==8 and all(r['symbol']['name']==names[0] for r in refs), 'TX references')
            tables = [s for s in original.sections if s['type']==2]
            need(len(tables)==1, 'symbol table')
            tab = tables[0]
            indices = [i for i,s in enumerate(original.symbol_tables[tab['index']]) if s['name']==names[0] and s['index']==idx]
            need(len(indices)==1, 'TX entry')
            raw = bytearray(original.raw); off = tab['offset']+16*indices[0]
            struct.pack_into('<I',raw,off+4,0); struct.pack_into('<H',raw,off+14,0)
            editable=d/'editable.o'; editable.write_bytes(raw)
            stripped=d/'stripped.o'; run([tool('llvm-objcopy'),'--remove-section='+owner,editable,stripped])
            stripped_elf=ELF(stripped); expected=tx['entry_relocations'](original)
            need(owner not in stripped_elf.byname and sum(expected.values())==8, 'strip')
            tx['check_stripped_relocations'](stripped_elf,expected)
            bad=d/'reloc.o'; bad.write_bytes(tx['mutate_entry_addend'](stripped_elf))
            try: tx['check_stripped_relocations'](ELF(bad),expected)
            except ValueError: pass
            else: raise ValueError('relocation mutation accepted')
            replacements={0xd190:'.leaf_d190',0xf992:'.leaf_f992',0xd754:'.leaf_d754'}
            def script(replace):
                lines=['OUTPUT_ARCH(riscv)','PHDRS { evidence PT_NULL FLAGS(0); }','SECTIONS {']
                for i,(start,end,name) in enumerate(selected):
                    section = '.text.tx' if replace and name==owner else replacements.get(start,name)
                    lines.append(f' .output_{i} 0x{start:x} : SUBALIGN(1) {{ KEEP(*({section})) }} :NONE')
                lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }','}']
                path=d/('replacement.ld' if replace else 'baseline.ld'); path.write_text('\n'.join(lines)+'\n'); return path
            owner_positions = [i for i, (_, _, name) in enumerate(selected) if name == owner]
            need(len(owner_positions) == 1, 'selected TX output section')
            output_section = '.output_' + str(owner_positions[0])
            baseline_script=script(False); replacement_script=script(True)
            src=d/'candidate.c'; candidate=d/'candidate.o'
            def compile_source(text):
                src.write_text(text,encoding='utf-8')
                run([tool('clang'),'--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-x',language,'-std='+standard,'-c',src,'-o',candidate])
            def link(output, replacement, w, gp=0x20004000):
                return run([tool('ld.lld'),'--no-undefined','--relax','--relax-gp','--error-limit=0','-T',replacement_script if replacement else baseline_script, stripped if replacement else obj, *([candidate] if replacement else []), '--defsym=__global_pointer$='+hex(gp), *['--defsym='+k+'='+hex(v) for k,v in w.items()],'-o',output],check=False)
            compile_source(source)
            strict=link(d/'strict.elf',True,{})
            missing=set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)',strict.stderr))
            need(strict.returncode!=0 and missing==set(witness)-{'__tsl9v4160_data_2000b18c'},'strict undefined inventory: '+str(sorted(missing))+' expected='+str(sorted(witness)))
            b=d/'baseline.elf'; out=d/'result.elf'
            for path,repl in ((b,False),(out,True)):
                r=link(path,repl,witness); need(r.returncode==0,'link: '+r.stderr)
            before=ab['snapshot'](ELF,b,selected); after=ab['snapshot'](ELF,out,selected)
            check_gp(ELF(b), ab['gp_status']); check_gp(ELF(out), ab['gp_status'])
            check_placement(before, selected); check_placement(after, selected)
            check_ram(after, owner, tx['decode_ram_address'])
            wrong_gp = d/'wrong-gp.elf'
            r = link(wrong_gp, True, witness, gp=0x20004001)
            need(r.returncode == 0, 'wrong GP control link: ' + r.stderr)
            try: check_gp(ELF(wrong_gp), ab['gp_status'])
            except ValueError as exc: need(str(exc) == 'gp symbol', 'wrong GP control reason: ' + str(exc))
            else: raise ValueError('wrong GP accepted')
            wrong_witness = d/'wrong-witness.elf'
            r = link(wrong_witness, True, dict(witness, tsl9_witness_10408=witness['tsl9_witness_10408'] + 1))
            need(r.returncode == 0, 'wrong 10408 witness control link: ' + r.stderr)
            wrong_snapshot = ab['snapshot'](ELF, wrong_witness, selected)
            check_gp(ELF(wrong_witness), ab['gp_status'])
            check_placement(wrong_snapshot, selected)
            try: diag['check_10408_original_sections'](wrong_snapshot, image)
            except ValueError as exc: need(str(exc) == 'original section bytes .text.tsl9_state_leaf_entry_10408', 'wrong witness control reason: ' + str(exc))
            else: raise ValueError('wrong 10408 witness accepted')
            diag['check_10408_original_sections'](after,image)
            check_jals(after)
            # Mutate independent copies of the actual linked ELF, not synthetic snapshots.
            linked = ELF(out)
            def mutated_snapshot(name, offset, mask):
                section = linked.byname[after[name][0]]
                raw = bytearray(linked.raw)
                raw[section['offset'] + offset] ^= mask
                path = d / 'mutation.elf'
                path.write_bytes(raw)
                return ab['snapshot'](ELF, path, selected)
            bad_snapshot = mutated_snapshot(owner, 0x8ad6 - 0x8a56 + 2, 1)
            try: check_ram(bad_snapshot, owner, tx['decode_ram_address'])
            except ValueError as exc: need(str(exc) == 'TX RAM address mismatch', 'RAM mutation failed for wrong reason: ' + str(exc))
            else: raise ValueError('RAM address mutation accepted')
            print(f'{mode}: GP symbol verified at assumed 0x20004000; wrong GP rejected by symbol guard; wrong 10408 witness rejected by leaf-byte guard; RAM fixed-PC pair decoded to 0x2000b18c and byte mutation rejected')
            name, off, _ = JAL_SITES[0]
            bad_snapshot = mutated_snapshot(name, off, 0x80)
            try: check_jals(bad_snapshot)
            except ValueError as exc: need(str(exc) == 'JAL rd ' + name, 'JAL mutation failed for wrong reason: ' + str(exc))
            else: raise ValueError('JAL rd mutation accepted')
            for name in ('.text.tsl9_events_139a6', '.text.tsl9_state_leaf_entry_10408'):
                bad_snapshot = mutated_snapshot(name, 0, 1)
                try: diag['check_10408_original_sections'](bad_snapshot, image)
                except ValueError as exc: need(str(exc) == 'original section bytes ' + name, 'byte mutation failed for wrong reason: ' + str(exc))
                else: raise ValueError('caller/leaf mutation accepted: ' + name)
            print(f'{mode}: 12 JAL sites checked; linked JAL rd and separate 0x10408 caller/leaf mutations rejected')
            diffs=diag['compare_original'](after,image)
            prior_diffs=diag['compare_original'](before,image)
            need(prior_diffs['different_bytes']==93 and all(x['section']==owner for x in prior_diffs['sections']), 'baseline expected TX differences changed')
            changes=ab['compare'](before,after)
            print(json.dumps({'mode':mode,'strict_undefined':sorted(missing),'selected_original_differences':diffs['different_bytes'],'baseline_changed_sections':[x['input_section'] for x in changes],'note':'bounded checks only; provenance incomplete'},default=str))
            need(diffs['different_bytes']==0,'selected BIN mismatch')
            need(len(changes)==1 and changes[0].get('input_section')==owner,'baseline changes not limited to one TX section')
            e=ELF(out); phoff=struct.unpack_from('<I',e.raw,28)[0]; size,count=struct.unpack_from('<HH',e.raw,42)
            need(all(struct.unpack_from('<I',e.raw,phoff+i*size)[0]!=1 for i in range(count)),'PT_LOAD')
            baseline_elf = ELF(b)
            check_symbols(baseline_elf, e, output_section, names)
            alias = '.set tsl9_tx_oversized_return,tx_study+278'
            need(source.count(alias) == 1, 'absolute-symbol mutation anchor')
            compile_source(source.replace(alias, '.set tsl9_tx_oversized_return,0x8b6c'))
            absolute_path = d/'absolute.elf'
            r = link(absolute_path, True, witness)
            need(r.returncode == 0, 'absolute control link: ' + r.stderr)
            absolute = ELF(absolute_path)
            need(ab['snapshot'](ELF, absolute_path, selected) == after, 'absolute control changed selected bytes')
            good = [s for s in e.symbols if s['name'] == names[2]]
            bad = [s for s in absolute.symbols if s['name'] == names[2]]
            need(len(good) == len(bad) == 1 and bad[0]['index'] == 0xfff1 and all(good[0][k] == bad[0][k] for k in ('value', 'size', 'info', 'other')), 'absolute control is not same-address same-metadata SHN_ABS')
            try: check_symbols(baseline_elf, absolute, output_section, names)
            except ValueError as exc: need(str(exc) == 'symbol owner changed: ' + names[2], 'absolute control failed for wrong reason: ' + str(exc))
            else: raise ValueError('absolute TX symbol accepted')
            print(f'{mode}: TX symbols=3 metadata/ownership matched {output_section}; same-address ABS control rejected')
    raise ValueError('FAIL-CLOSED: eight-leaf provenance and broader ownership controls remain incomplete')

if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print('FAIL: '+str(exc),file=sys.stderr)
        sys.exit(1)
