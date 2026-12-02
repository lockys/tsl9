#!/usr/bin/env python3
"""Offline fixed-input linker A/B; outputs are not firmware."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v4160-four-leaf-pic-link' / 'probe.py'
base = runpy.run_path(str(OLD))
require, sha, W = base['require'], base['sha'], base['W']
RUN, MAP, PINS = base['RUN'], base['MAP'], base['PINS']
GP = '__global_pointer$'

def snapshot(ELF, path, selected):
    e = ELF(path)
    sections = [s for s in e.sections if s['flags'] & 2 and (s['size'] or s['name'].startswith('.output_'))]
    by_output = {s['name']: s for s in sections}
    require(len(by_output) == len(sections), 'duplicate output section name')
    names = {'.output_' + str(i): name for i, (_, _, name) in enumerate(selected)}
    result = {}
    for output, s in by_output.items():
        name = names.get(output, '<extra output> ' + output)
        require(s['type'] != 8, 'NOBITS output section: ' + output)
        data = e.data(s)
        require(len(data) == s['size'], 'section byte length')
        result[name] = (output, s['address'], s['size'], data)
    phoff = struct.unpack_from('<I', e.raw, 28)[0]
    phsize, phcount = struct.unpack_from('<HH', e.raw, 42)
    require(all(struct.unpack_from('<I', e.raw, phoff+i*phsize)[0] != 1 for i in range(phcount)), 'PT_LOAD')
    return result

def compare(a, b):
    changes = []
    for name in sorted(a.keys() | b.keys()):
        x, y = a.get(name), b.get(name)
        fields = ['name', 'vma', 'size', 'bytes']
        differing = fields if x is None or y is None else [fields[i] for i in range(4) if x[i] != y[i]]
        if differing:
            def desc(v):
                return None if v is None else {'output_name': v[0], 'vma': v[1], 'size': v[2], 'sha256': sha(v[3]), 'bytes_hex': v[3].hex()}
            changes.append({'input_section': name, 'fields': differing, 'no_relax': desc(x), 'relax': desc(y)})
    return changes

def digest(s, selected):
    h = hashlib.sha256()
    order = {name: i for i, (_, _, name) in enumerate(selected)}
    for name in sorted(s, key=lambda n: (order.get(n, len(order)), n)):
        h.update(s[name][3])
    return h.hexdigest()

def relocation_inventory(e):
    require(e.kind == 1, 'input must be ET_REL')
    out = []
    for sec_index, sec in enumerate(e.sections):
        if sec['type'] not in (4, 9): continue
        require(sec['type'] == 4 and sec['entry_size'] == 12 and sec['size'] % 12 == 0, 'expected RELA')
        require(0 < sec['info'] < len(e.sections), 'invalid relocation owner')
        require(sec['link'] in e.symbol_tables, 'invalid relocation symbol table')
        owner = e.sections[sec['info']]
        syms = e.symbol_tables[sec['link']]
        for index in range(sec['size'] // 12):
            offset, info, addend = struct.unpack_from('<IIi', e.raw, sec['offset'] + 12 * index)
            require(offset < owner['size'], 'relocation offset outside owner')
            require(info >> 8 < len(syms), 'invalid relocation symbol')
            if info & 255 in (43, 51):
                out.append({'relocation_section': sec['name'], 'relocation_section_index': sec_index, 'owner': owner['name'], 'owner_section_index': sec['info'], 'index': index, 'offset': offset, 'type': info & 255, 'symbol_index': info >> 8, 'symbol': syms[info >> 8]['name'], 'addend': addend})
    return out

def gp_status(symbols):
    found = [s for s in symbols if s['name'] == GP and s['index'] != 0]
    if not found: return 'missing'
    if len(found) != 1 or found[0]['value'] != 0x20004000: return 'wrong'
    return 'verified'

def inventory_checks():
    sec = {'type': 4, 'entry_size': 12, 'size': 36, 'info': 1, 'link': 3, 'offset': 0, 'name': '.rela.test'}
    e = SimpleNamespace(kind=1, sections=[{'type': 0}, {'type': 1, 'name': '.test', 'size': 8}, sec],
                        symbol_tables={3: [{'name': ''}, {'name': 'target'}]},
                        raw=b''.join(struct.pack('<IIi', *r) for r in [(0, 1 << 8 | 43, -4), (7, 1 << 8 | 51, 9), (1, 1 << 8 | 42, 0)]))
    expected = [{'relocation_section': '.rela.test', 'relocation_section_index': 2, 'owner': '.test', 'owner_section_index': 1, 'index': i, 'offset': off, 'type': typ, 'symbol_index': 1, 'symbol': 'target', 'addend': add} for i, off, typ, add in [(0, 0, 43, -4), (1, 7, 51, 9)]]
    require(relocation_inventory(e) == expected, 'inventory exact synthetic 43/51')
    checks = {'nonzero_43_51_exact': True}
    for name, change, message in [('owner_zero', lambda: sec.update(info=0), 'invalid relocation owner'), ('owner_oob', lambda: sec.update(info=3), 'invalid relocation owner'), ('offset_43_oob', lambda: setattr(e, 'raw', struct.pack('<IIi', 8, 43, 0) + e.raw[12:]), 'relocation offset outside owner'), ('offset_51_oob', lambda: setattr(e, 'raw', e.raw[:12] + struct.pack('<IIi', 8, 51, 0) + e.raw[24:]), 'relocation offset outside owner'), ('not_et_rel', lambda: setattr(e, 'kind', 2), 'input must be ET_REL')]:
        old_info, old_raw, old_kind = sec['info'], e.raw, e.kind
        change()
        try:
            relocation_inventory(e)
        except ValueError as ex:
            require(str(ex) == message, name + ' wrong rejection')
        else:
            raise ValueError(name + ' accepted')
        sec['info'], e.raw, e.kind = old_info, old_raw, old_kind
        checks[name] = 'rejected: ' + message
    require(gp_status([]) == 'missing' and gp_status([{'name': GP, 'index': 0, 'value': 0x20004000}]) == 'missing' and gp_status([{'name': GP, 'index': 0xfff1, 'value': 0x20004001}]) == 'wrong' and gp_status([{'name': GP, 'index': 0xfff1, 'value': 0x20004000}]) == 'verified', 'gp mutations')
    checks['gp_missing_undefined_wrong_and_correct'] = True
    return checks

def main():
    p = argparse.ArgumentParser(); p.add_argument('--linker', required=True, type=Path); args = p.parse_args()
    ld = args.linker.resolve()
    result = {'passed': False, 'linker': str(ld), 'gp': hex(0x20004000), 'modes': {}}
    try:
        # Original probe independently enforces every original pin, no-relax witness,
        # leaf/call-site and negative check without editing or weakening it.
        r = subprocess.run([sys.executable, '-B', str(OLD), '--linker', str(ld)], capture_output=True, text=True)
        require(r.returncode == 0, 'original no-relax probe failed: ' + r.stdout + r.stderr)
        baseline = json.loads(r.stdout)
        result['original_no_relax'] = baseline
        result['controlled_checks'] = inventory_checks()
        mapping = json.loads(MAP.read_text(encoding='utf-8'))
        ELF = runpy.run_path(str(RUN / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
        with tempfile.TemporaryDirectory(prefix='relax-ab-') as td:
            tmp = Path(td)
            for mode, pin in PINS.items():
                obj = RUN / 'aggregate' / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')
                require(sha(obj.read_bytes()) == pin, 'aggregate pin')
                e = ELF(obj); selected = []
                for s in e.sections:
                    if not (s['flags'] & 2 and s['size']) or s['type'] == 8 or s['name'] in mapping['exclude_sections']: continue
                    m = re.search(r'_([0-9a-f]+)$', s['name'])
                    if s['name'] in mapping['exceptions']: start = mapping['exceptions'][s['name']]
                    elif m: start = int(m[1], 16)
                    else: continue
                    end = start + s['size']
                    if not 0x8000 <= start < end <= 0x1ac00: continue
                    require(all(end <= lo or start >= hi for lo, hi in ((0x14056, 0x14c8a), (0x1a69c, 0x1a6a0))), 'excluded range')
                    require(re.fullmatch(r'[.A-Za-z0-9_]+', s['name']), 'section name')
                    selected.append((start, end, s['name']))
                selected.sort()
                require(len(selected) == mapping['expected_sections'] == 6266 and sum(b-a for a,b,_ in selected) == mapping['expected_bytes'] == 73672 and len({n for _,_,n in selected}) == len(selected) and all(b <= c for (_,b,_),(c,_,_) in zip(selected, selected[1:])), 'layout coverage')
                layout = tmp / (mode + '.ld')
                lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
                lines += [f' .output_{i} 0x{start:x} : SUBALIGN(1) {{ KEEP(*({name})) }} :NONE' for i,(start,_,name) in enumerate(selected)]
                lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}']
                layout.write_text('\n'.join(lines) + '\n', encoding='utf-8')
                entry = {'input_relax_align': relocation_inventory(e), 'variants': {}}
                result['modes'][mode] = entry
                snapshots = {}
                for variant, flags in [('no_relax', ['--no-relax']), ('relax', ['--relax', '--relax-gp'])]:
                    def link(tag, witnesses):
                        dest = tmp / (mode + variant + tag + '.elf')
                        cmd = [str(ld), '--no-undefined', *flags, '--error-limit=0', '-T', str(layout), str(obj), '--defsym='+GP+'=0x20004000', *['--defsym='+k+'='+hex(v) for k,v in witnesses.items()], '-o', str(dest)]
                        return subprocess.run(cmd, capture_output=True, text=True), dest
                    strict, _ = link('strict', {})
                    missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', strict.stderr))
                    require(strict.returncode != 0 and missing == set(W), variant + ' strict undefined: ' + strict.stderr)
                    good, dest = link('witness', W)
                    require(good.returncode == 0, variant + ' witness link: ' + good.stderr)
                    snap = snapshot(ELF, dest, selected); snapshots[variant] = snap
                    symbols = ELF(dest).symbols
                    gp = gp_status(symbols)
                    require(gp != 'wrong', variant + ' incorrect gp symbol')
                    found_gp = [s for s in symbols if s['name'] == GP and s['index'] != 0]
                    entry['variants'][variant] = {'strict_undefined': sorted(missing), 'linked_sha256': digest(snap, selected), 'gp_symbol': {'status': gp, 'definitions': [{'value': s['value'], 'section_index': s['index']} for s in found_gp]}}
                a, b = snapshots['no_relax'], snapshots['relax']
                require(digest(a, selected) == mapping['selected_linked_sha256'], 'no-relax pin mismatch')
                require(len(a) == len(selected) and all(n in a and a[n][1:3] == (start, end-start) for start,end,n in selected), 'no-relax placement pin')
                changes = compare(a, b)
                entry['changed_sections'] = changes
                entry['equal'] = not changes
                # Exercise the actual A/B comparator with exact in-memory mutations.
                name = selected[0][2]; require(not name.startswith('.text.tsl9_state_leaf_entry_'), 'non-leaf mutation')
                original = a[name]; mutations = {'byte': (original[0], original[1], original[2], bytes([original[3][0] ^ 1]) + original[3][1:]), 'vma': (original[0], original[1]+1, original[2], original[3]), 'size': (original[0], original[1], original[2]-1, original[3][:-1])}
                entry['mutation_checks'] = {}
                for kind, value in mutations.items():
                    mutant = dict(a); mutant[name] = value
                    delta = compare(a, mutant)
                    expected = {'byte': ['bytes'], 'vma': ['vma'], 'size': ['size', 'bytes']}[kind]
                    require(len(delta) == 1 and delta[0]['input_section'] == name and delta[0]['fields'] == expected, 'mutation comparator ' + kind)
                    entry['mutation_checks'][kind] = {'section': name, 'fields': delta[0]['fields'], 'rejected': True}
        result['passed'] = all(m['equal'] for m in result['modes'].values())
        if not result['passed']: result['error'] = 'A/B output differs; inspect changed_sections'
    except Exception as ex:
        result['error'] = str(ex)
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1

if __name__ == '__main__': sys.exit(main())
