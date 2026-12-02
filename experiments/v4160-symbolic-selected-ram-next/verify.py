#!/usr/bin/env python3
"""Fresh selected-link TX replacement experiment; all generated files are temporary."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
OWNER = '.text.tsl9_tx_composite'
NAMES = ('tsl9_filter_external_8a56', '__tsl9v4160_call_8a56', 'tsl9_tx_oversized_return')
RAM = '__tsl9v4160_data_2000b18c'
# Independently observed from the C and C++ aggregate relocation tables.
EXPECTED_ENTRY_RELOCATIONS = Counter([
    (0x10, 45, 0, '.text.tsl9_filter_emit_8358', 'tsl9_filter_external_8a56'),
    (0x04, 17, 0, '.text.tsl9_events_13b2c', 'tsl9_filter_external_8a56'),
    (0x08, 17, 0, '.text.tsl9_events_13b78', 'tsl9_filter_external_8a56'),
    (0x04, 17, 0, '.text.tsl9_events_13c2a', 'tsl9_filter_external_8a56'),
    (0x10, 17, 0, '.text.tsl9_callback_flow_block_13598', 'tsl9_filter_external_8a56'),
    (0x0a, 17, 0, '.text.tsl9_ota_replies_block_9bd6', 'tsl9_filter_external_8a56'),
    (0x08, 17, 0, '.text.tsl9_ota_replies_block_13ea4', 'tsl9_filter_external_8a56'),
    (0x10, 45, 0, '.text.tsl9_callback_completion_block_840c', 'tsl9_filter_external_8a56'),
])
WITNESSES = {RAM: 0x2000b18c, 'tsl9_boot_resident_40000': 0x40000, 'tsl9_incoming_external_14056': 0x14056,
             'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48,
             'tsl9_record_field_transitions_static_data_1a078': 0x1a078,
             'tsl9_registered_callbacks_static_data_1a638': 0x1a638,
             'tsl9_settings_default_data_1a69c': 0x1a69c}
MUTATIONS = [('addi a5, zero, 1039', 'addi a5, zero, 1038'),
             ('.insn b 0x63, 6, a5, a3, .Learly', '.insn b 0x63, 7, a5, a3, .Learly'),
             ('.insn b 0x63, 6, a5, a3, .Learly', '.insn b 0x63, 6, a5, a3, .Learly-2'),
             ('.insn cj 1, 5, .Lloop', '.insn cj 1, 5, .Lloop+2')]

def require(ok, message):
    if not ok:
        raise ValueError(message)

def run(cmd, check=True):
    p = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
    if check and p.returncode:
        raise ValueError('command failed: ' + str(cmd) + '\n' + p.stderr[-4000:])
    return p

def decode_ram_address(code, pc):
    """Decode only AUIPC a3 / ADDI a3,a3,imm12; arithmetic is RV32."""
    require(len(code) == 8, 'RAM address pair length')
    upper, lower = struct.unpack('<II', code)
    require((upper & 0xfff) == 0x697, 'expected AUIPC a3')
    require((lower & 0x000fffff) == 0x68693, 'expected ADDI a3,a3')
    immediate = (lower >> 20) & 0xfff
    if immediate & 0x800:
        immediate -= 0x1000
    return (pc + (upper & 0xfffff000) + immediate) & 0xffffffff

def check_ram_address(elf):
    section = elf.byname.get('.tx_replacement')
    require(section is not None and section['address'] == 0x8a56 and section['size'] == 280, 'TX RAM address section')
    offset = 0x8ad6 - section['address']
    require(decode_ram_address(elf.data(section)[offset:offset + 8], section['address'] + offset) == 0x2000b18c, 'TX RAM address mismatch')

def check_ram_section(elf):
    section = elf.byname.get('.ram')
    require(section is not None and (section['address'], section['size'], section['type']) ==
            (0x2000b18c, 2124, 8) and section['flags'] & 3 == 3, 'RAM section mismatch')
    return section

def check_selected_bytes(data, image):
    differences = [a for a in data if data[a] != image[a - 0x8000]]
    require(not differences, 'selected BIN differences')

def check_ram_symbol(elf, section, address):
    symbols = [s for s in elf.symbols if s['name'] == RAM]
    require(len(symbols) == 1, 'RAM symbol count')
    s = symbols[0]
    require((s['index'], s['size'], s['info'], s['other'], s['value']) ==
            (section['index'], 2124, 0x11, 0, address), 'RAM symbol definition mismatch')

def check_tx_relocations(elf):
    require(elf.kind == 1, 'TX expected ET_REL')
    rel = [(r['owner'], r['offset'], r['type'], r['symbol']['name'], r['addend']) for r in elf.relocations]
    require(rel == [('.text.tx', 128, 23, RAM, 0), ('.text.tx', 132, 24, '.Lpcrel_tx_ram', 0)], 'TX relocation mismatch')
    hi, lo = (r['symbol'] for r in elf.relocations)
    require(hi['index'] == 0 and hi['value'] == 0, 'RAM symbol must be undefined')
    require(lo['index'] == elf.byname['.text.tx']['index'] and lo['value'] == 128, 'LO anchor mismatch')


def negative(fn, message):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == message, 'wrong negative-control failure: ' + str(exc))
    else:
        raise ValueError('negative control accepted: ' + message)


def entry_relocations(elf):
    """Project external references to the TX entry without unstable ELF indexes."""
    return Counter((r['offset'], r['type'], r['addend'], r['owner'], r['symbol']['name'])
                   for r in elf.relocations
                   if r['owner'] != OWNER and r['symbol']['name'] == NAMES[0])

def check_stripped_relocations(elf, expected):
    symbols = [s for s in elf.symbols if s['name'] == NAMES[0]]
    require(len(symbols) == 1 and symbols[0]['index'] == 0, 'TX entry not uniquely undefined')
    require(entry_relocations(elf) == expected, 'TX entry relocation projection changed')

def check_symbols(base, linked):
    section = linked.byname.get('.tx_replacement')
    require(section is not None and section['address'] == 0x8a56 and section['size'] == 280, 'replacement ownership section mismatch')
    for name in NAMES:
        old = [s for s in base.symbols if s['name'] == name]
        new = [s for s in linked.symbols if s['name'] == name]
        require(len(old) == len(new) == 1 and all(old[0][k] == new[0][k] for k in ('value', 'size', 'info', 'other')), 'symbol metadata changed: ' + name)
        require(new[0]['index'] == section['index'] and 0 <= new[0]['value'] - section['address'] < section['size'], 'symbol owner changed: ' + name)

def mutate_entry_addend(elf):
    """Alter one actual external RELA entry, without changing its referenced symbol."""
    raw = bytearray(elf.raw)
    for sec in elf.sections:
        if sec['type'] != 4 or elf.sections[sec['info']]['name'] == OWNER:
            continue
        symbols = elf.symbol_tables[sec['link']]
        for off in range(sec['offset'], sec['offset'] + sec['size'], 12):
            info = struct.unpack_from('<I', raw, off + 4)[0]
            if symbols[info >> 8]['name'] == NAMES[0]:
                raw[off + 8] ^= 1
                return raw
    raise ValueError('no external TX entry relocation to mutate')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args()
    def tool(name):
        p = args.tool_dir / (name + '.exe')
        return p if p.is_file() else args.tool_dir / name
    image = IMAGE.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == SHA, 'reference identity mismatch')
    reader = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
    source = (ROOT / 'experiments/v4160-tx-symbolic-overlay-next/tx.c').read_text(encoding='utf-8')
    tree = ast.parse((ROOT / 'src/native/tx_candidate/verify.py').read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assignments['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assignments['common']), '<profile>', 'eval'), env)
    with tempfile.TemporaryDirectory(prefix='tx-selected-link-') as tmp:
        d = Path(tmp)
        baseline = d / 'baseline'
        result = run([sys.executable, '-I', '-B', *(['-' + 'O' * sys.flags.optimize] if sys.flags.optimize else []), ROOT / 'scripts/build-compact-source-layout.py', '--tool-dir', args.tool_dir, '--out', baseline])
        facts = json.loads(result.stdout)
        require(facts['passed'] and not facts['flashable'] and facts['diagnostic_pt_load'] == 0, 'baseline failed')
        defs = ['--defsym=' + k + '=' + hex(v) for k, v in WITNESSES.items() if k != RAM]
        for mode, language, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
            base = reader(baseline / ('NOT-FLASHABLE-compact-source-layout-' + mode + '.elf'))
            aggregate = baseline / 'source' / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')
            original_obj = reader(aggregate)
            require(OWNER in original_obj.byname and original_obj.byname[OWNER]['size'] == 280, 'owner mismatch')
            # Convert the externally referenced definition to an undefined symbol in
            # a private copy, retaining its relocation records for the new owner.
            owner_index = original_obj.byname[OWNER]['index']
            refs = [r for r in original_obj.relocations if r['symbol']['index'] == owner_index and r['owner'] != OWNER]
            require(len(refs) == 8 and all(r['symbol']['name'] == NAMES[0] for r in refs), 'unexpected owner references')
            require(entry_relocations(original_obj) == EXPECTED_ENTRY_RELOCATIONS, 'original TX entry relocation projection mismatch')
            altered_original = d / (mode + '-altered-original-relocation.o')
            altered_original.write_bytes(mutate_entry_addend(original_obj))
            negative(lambda: require(entry_relocations(reader(altered_original)) == EXPECTED_ENTRY_RELOCATIONS,
                                     'original TX entry relocation projection mismatch'),
                     'original TX entry relocation projection mismatch')
            raw = bytearray(original_obj.raw)
            tables = [s for s in original_obj.sections if s['type'] == 2]
            require(len(tables) == 1, 'symbol tables')
            tab = tables[0]
            indices = [i for i, s in enumerate(original_obj.symbol_tables[tab['index']]) if s['name'] == NAMES[0] and s['index'] == owner_index]
            require(len(indices) == 1, 'entry definition')
            offset = tab['offset'] + 16 * indices[0]
            struct.pack_into('<I', raw, offset + 4, 0)
            struct.pack_into('<H', raw, offset + 14, 0)
            editable = d / (mode + '-undef.o')
            editable.write_bytes(raw)
            stripped = d / (mode + '-stripped.o')
            run([tool('llvm-objcopy'), '--remove-section=' + OWNER, editable, stripped])
            stripped_elf = reader(stripped)
            require(OWNER not in stripped_elf.byname, 'owner not removed')
            check_stripped_relocations(stripped_elf, EXPECTED_ENTRY_RELOCATIONS)
            altered = d / (mode + '-altered-relocation.o')
            altered.write_bytes(mutate_entry_addend(stripped_elf))
            negative(lambda: check_stripped_relocations(reader(altered), EXPECTED_ENTRY_RELOCATIONS), 'TX entry relocation projection changed')
            layout_text = (baseline / ('diagnostic-' + mode + '.ld')).read_text(encoding='utf-8')
            lines = [line for line in layout_text.splitlines() if 'KEEP(*(' + OWNER + '))' in line]
            require(len(lines) == 1 and '0x8a56' in lines[0], 'owner placement mismatch')
            layout = d / (mode + '.ld')
            layout_text = layout_text.replace(lines[0], ' .tx_replacement 0x8a56 : SUBALIGN(1) { KEEP(*(.text.tx)) } :NONE')
            ram_script = '''
 .ram 0x2000b18c (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) } :NONE
 ASSERT(ADDR(.ram) == 0x2000b18c, "RAM placement")
 ASSERT(SIZEOF(.ram) == 2124, "RAM size")
 ASSERT(__tsl9v4160_data_2000b18c == ADDR(.ram), "RAM symbol placement")
'''
            # Add within SECTIONS rather than after its closing brace.
            pos = layout_text.find('/DISCARD/')
            require(pos >= 0, 'layout missing closing brace')
            layout.write_text(layout_text[:pos] + ram_script + layout_text[pos:], encoding='utf-8')
            ram_obj = d / (mode + '-ram.o')
            run([tool('clang'), *common, '-x', language, '-std=' + standard, *(['-fno-exceptions'] if mode == 'cpp' else []), '-c', ROOT / 'src/native/tx_candidate/conditional_storage.c', '-o', ram_obj])
            ram_elf = reader(ram_obj)
            rs = ram_elf.byname['.bss.tsl9_tx_storage']
            require((rs['type'], rs['size'], rs['alignment']) == (8, 2124, 4), 'RAM object section')
            check_ram_symbol(ram_elf, rs, 0)
            src, obj, output = d / 'candidate.c', d / 'candidate.o', d / (mode + '.elf')
            def compile_and_link(text, strict=False):
                src.write_text(text, encoding='utf-8')
                run([tool('clang'), *common, '-x', language, '-std=' + standard, *(['-fno-exceptions'] if mode == 'cpp' else []), '-c', src, '-o', obj])
                cmd = [tool('ld.lld'), '--no-undefined', '--no-relax', '-T', layout, stripped, obj]
                return run([*cmd, *([] if strict else [ram_obj, *defs]), '-o', output], check=not strict)
            # First test all seven missing without RAM script assertions.
            full_layout = layout.read_text(encoding='utf-8')
            layout.write_text(full_layout.replace(ram_script, ''), encoding='utf-8')
            strict = compile_and_link(source, True)
            missing = set(re.findall(r'undefined symbol: ([^\r\n]+)', strict.stderr))
            require(strict.returncode != 0 and missing == set(WITNESSES), 'strict undefined inventory mismatch: ' + str(missing))
            layout.write_text(full_layout, encoding='utf-8')
            strict_six = run([tool('ld.lld'), '--no-undefined', '--no-relax', '-T', layout, stripped, obj, ram_obj, '-o', output], check=False)
            missing_six = {line.split("undefined symbol: ", 1)[1] for line in strict_six.stderr.splitlines() if "undefined symbol: " in line}
            require(strict_six.returncode != 0 and missing_six == set(WITNESSES) - {RAM}, 'strict six undefined mismatch: ' + str(missing_six))
            compile_and_link(source)
            tx_obj = reader(obj)
            check_tx_relocations(tx_obj)
            bad_obj = bytearray(tx_obj.raw)
            rela = [s for s in tx_obj.sections if s['type'] == 4 and tx_obj.sections[s['info']]['name'] == '.text.tx']
            require(len(rela) == 1 and rela[0]['size'] == 24, 'TX relocation section mismatch')
            info_offset = rela[0]['offset'] + 4
            info = struct.unpack_from('<I', bad_obj, info_offset)[0]
            struct.pack_into('<I', bad_obj, info_offset, (info & ~0xff | 24))
            mutated_obj = d / (mode + '-bad-tx-reloc.o')
            mutated_obj.write_bytes(bad_obj)
            negative(lambda: check_tx_relocations(reader(mutated_obj)), 'TX relocation mismatch')
            # Linker negatives use real providers/objects, not simulated exceptions.
            def bad_link(script, objects, expected):
                p = run([tool('ld.lld'), '--no-undefined', '--no-relax', '-T', script, stripped, obj, *objects, *defs, '-o', output], check=False)
                require(p.returncode != 0 and expected in p.stderr, "negative link attribution: " + expected + p.stderr)
            bad_link(layout, [], 'undefined symbol: ' + RAM)
            misplaced = d / (mode + '-misplaced.ld')
            misplaced.write_text(full_layout.replace('.ram 0x2000b18c', '.ram 0x2000b190'), encoding='utf-8')
            bad_link(misplaced, [ram_obj], 'RAM placement')
            small = d / (mode + '-small.c')
            small.write_text('unsigned char ' + RAM + '[2120] __attribute__((used,aligned(4),section(".bss.tsl9_tx_storage")));', encoding='ascii')
            small_obj = d / (mode + '-small.o')
            run([tool('clang'), *common, '-x', 'c', '-std=c11', '-c', small, '-o', small_obj])
            bad_link(layout, [small_obj], 'RAM size')
            bad_link(layout, [ram_obj, ram_obj], 'duplicate symbol: ' + RAM)
            compile_and_link(source)
            linked = reader(output)
            def collect(elf):
                sections = sorted((s for s in elf.sections if s['flags'] & 2 and s['size']), key=lambda s: s['address'])
                sections = [s for s in sections if s['name'] != '.ram']
                require(len(sections) == 6266, 'section count')
                data = {}
                for s in sections:
                    start, end = s['address'], s['address'] + s['size']
                    require(s['type'] == 1 and 0x8000 <= start < end <= 0x1ac00, 'section range/type')
                    require(all(end <= lo or start >= hi for lo, hi in ((0x14056, 0x14c8a), (0x1a69c, 0x1a6a0))), 'excluded range')
                    for i, b in enumerate(elf.data(s)):
                        require(start+i not in data, 'overlap')
                        data[start+i] = b
                require(len(data) == 73672, 'selected coverage')
                return data
            before, after = collect(base), collect(linked)
            require(before.keys() == after.keys(), 'selected coverage changed')
            check_selected_bytes(after, image)
            changes = [a for a in after if before[a] != after[a]]
            require(changes and all(0x8a56 <= a < 0x8b6e for a in changes), 'changes outside TX')
            check_symbols(base, linked)
            check_ram_address(linked)
            ram_section = check_ram_section(linked)
            check_ram_symbol(linked, ram_section, 0x2000b18c)
            # Mutate independent fields in copies of the successful linked ELF.
            symtabs = [s for s in linked.sections if s['type'] == 2]
            matches = [(tab, i) for tab in symtabs for i, symbol in enumerate(linked.symbol_tables[tab['index']]) if symbol['name'] == RAM]
            require(len(matches) == 1, 'RAM symbol mutation anchor')
            tab, index = matches[0]
            shoff = struct.unpack_from('<I', linked.raw, 32)[0]
            tx_section = linked.byname['.tx_replacement']
            mutations = [
                ('symbol', tab['offset'] + index * 16 + 8, lambda elf: check_ram_symbol(elf, elf.byname['.ram'], 0x2000b18c), 'RAM symbol definition mismatch'),
                ('section', shoff + ram_section['index'] * 40 + 8, check_ram_section, 'RAM section mismatch'),
                ('address', tx_section['offset'] + 0x8ad6 - tx_section['address'] + 6, check_ram_address, 'TX RAM address mismatch'),
            ]
            for name, offset, checker, message in mutations:
                raw = bytearray(linked.raw)
                raw[offset] ^= 1 if name != 'address' else 0x10
                mutant = d / (mode + '-bad-ram-' + name + '.elf')
                mutant.write_bytes(raw)
                negative(lambda: checker(reader(mutant)), message)
            phoff = struct.unpack_from('<I', linked.raw, 28)[0]
            phsize, phcount = struct.unpack_from('<HH', linked.raw, 42)
            require(all(struct.unpack_from('<I', linked.raw, phoff+i*phsize)[0] != 1 for i in range(phcount)), 'PT_LOAD found')
            # Same-address absolute symbol: bytes and metadata match, ownership must not.
            alias = '.set tsl9_tx_oversized_return,tx_study+278'
            require(source.count(alias) == 1, 'absolute-symbol mutation anchor')
            compile_and_link(source.replace(alias, '.set tsl9_tx_oversized_return,0x8b6c'))
            absolute = reader(output)
            require(collect(absolute) == after, 'absolute-symbol control unexpectedly changed bytes')
            negative(lambda: check_symbols(base, absolute), 'symbol owner changed: tsl9_tx_oversized_return')
            for old, new in MUTATIONS:
                require(source.count(old) == 1, 'ambiguous mutation')
                compile_and_link(source.replace(old, new))
                bad = collect(reader(output))
                delta = [a for a in after if after[a] != bad[a]]
                require(after.keys() == bad.keys() and delta and all(0x8a56 <= a < 0x8b6e for a in delta), 'mutation not isolated/detected')
                negative(lambda: check_selected_bytes(bad, image), 'selected BIN differences')
            print(f'{mode}: PASS selected=73672/73672 BIN exact, baseline TX differences={len(changes)}, strict undefined=7 without RAM/6 with RAM, symbols=3, entry relocations=8, RAM section-backed=0x2000b18c, relocation/absolute-symbol/RAM mutations rejected, instruction mutations=4, PT_LOAD=0')
    print('Offline diagnostic only; no image or flashable firmware produced.')

if __name__ == '__main__':
    main()
