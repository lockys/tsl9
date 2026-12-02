#!/usr/bin/env python3
"""Co-place eight extracted saved callers with split TX; diagnostic, not firmware."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import struct
import tempfile

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / 'experiments/v4160-tx-real-callers-next'
RVC = runpy.run_path(str(D / 'placed_rvc.py'))
TAIL = runpy.run_path(str(D / 'placed_tail.py'))
PROBE, SURVEY, COMPAT, ELF = (RVC[x] for x in ('PROBE', 'SURVEY', 'COMPAT', 'ELF'))
BASE, TARGET = RVC['BASE'], RVC['TARGET']
require, run, tool = RVC['require'], RVC['run'], RVC['tool']
# name, address, relocation offset, relocation kind, destination register, input bytes
CALLERS = [
 ('.text.tsl9_filter_emit_8358', 0x8358, 16, 45, 1, '83c6240003552400500089069305000c0120'),
 ('.text.tsl9_events_13b2c', 0x13b2c, 4, 17, 1, '9305000bef000000'),
 ('.text.tsl9_events_13b78', 0x13b78, 8, 17, 1, 'a2464a852286ce85ef000000'),
 ('.text.tsl9_events_13c2a', 0x13c2a, 4, 17, 1, '9305100def000000'),
 ('.text.tsl9_callback_flow_block_13598', 0x13598, 16, 17, 1, 'de9403d524009306c00450089305000aef000000'),
 ('.text.tsl9_ota_replies_block_9bd6', 0x9bd6, 10, 17, 1, '4e852286d28593062040ef000000'),
 ('.text.tsl9_ota_replies_block_13ea4', 0x13ea4, 8, 17, 0, 'ba863e86c68542856f000000'),
 ('.text.tsl9_callback_completion_block_840c', 0x840c, 16, 45, 1, '5a9903552900930624000a869305000c0120'),
]

def decode(data, pc, kind, rd):
    if kind == 45:
        require(rd == 1, 'C.JAL rd')
        return RVC['decode'](data, pc)
    word = int.from_bytes(data, 'little')
    require(len(data) == 4 and word & 127 == 0x6f and (word >> 7) & 31 == rd, 'JAL opcode or rd')
    imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
    return pc + (imm - (1 << 21) if imm & (1 << 20) else imm)

def validate(linked, image):
    require(linked.kind == 2, 'linked ELF type')
    outputs = {}
    for i, (name, addr, off, kind, rd, raw) in enumerate(CALLERS):
        sec = linked.byname['.caller' + str(i)]
        data = linked.data(sec)
        require((sec['address'], len(data), sec['type']) == (addr, len(bytes.fromhex(raw)), 1), 'caller placement ' + name)
        width = 2 if kind == 45 else 4
        require(decode(data[off:off+width], addr+off, kind, rd) == 0x8a56, 'destination ' + name)
        original = image[addr-0x8000:addr-0x8000+len(data)]
        require(decode(original[off:off+width], addr+off, kind, rd) == 0x8a56, 'original destination ' + name)
        require(data == original, 'caller BIN mismatch ' + name)
        outputs[name] = data.hex()
    tx = linked.byname['.tx']
    target = [s for s in linked.symbols if s['name'] == TARGET]
    require(len(target) == 1 and (target[0]['index'], target[0]['value']) == (tx['index'], 0x8a56), 'section-backed target')
    require((tx['address'], tx['size'], tx['type']) == (0x8a56, 280, 1) and linked.data(tx) == image[0xa56:0xb6e], 'TX BIN mismatch')
    ram = linked.byname['.ram']
    syms = [s for s in linked.symbols if s['name'] == COMPAT['NAME']]
    require((ram['address'], ram['size'], ram['type']) == (0x2000b18c, 2124, 8), 'RAM section')
    require(len(syms) == 1 and (syms[0]['index'], syms[0]['value'], syms[0]['size'], syms[0]['info'], syms[0]['other']) == (ram['index'], 0x2000b18c, 2124, 17, 0), 'RAM symbol')
    return outputs

def reject(linked, image, caller):
    try:
        validate(linked, image)
    except ValueError as exc:
        require(str(exc) == 'destination ' + caller, 'unexpected rejection: ' + str(exc))
    else:
        raise ValueError('mutated link accepted')

def main():
    RVC['decoder_tests']()
    survey = SURVEY['survey'](BASE)
    require(len(survey['cases']) == 4, 'four pinned aggregates required')
    image = COMPAT['IMAGE'].read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN pin')
    tree = ast.parse(COMPAT['PROFILE'].read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assignments['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assignments['common']), '<profile>', 'eval'), env)
    layout = 'PHDRS { diagnostic PT_NULL; }\nSECTIONS {\n'
    for i, (name, addr, _, _, _, _) in enumerate(CALLERS):
        layout += f' .caller{i} {addr:#x} : {{ KEEP(*({name})) }} :NONE\n'
    layout += ' .tx 0x8a56 : SUBALIGN(1) { KEEP(*(.text.tx)) } :NONE\n .ram 0x2000b18c (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) } :NONE\n}\n'
    results = {}
    with tempfile.TemporaryDirectory(prefix='tx-all-callers-') as tmp:
        d = Path(tmp).resolve()
        require(not d.is_relative_to(ROOT.resolve()), 'temporary directory must be outside repository')
        (d / 'layout.ld').write_text(layout, encoding='ascii')
        for name, case in survey['cases'].items():
            obj = ELF(BASE / name)
            require(hashlib.sha256(obj.raw).hexdigest() == case['sha256'], 'aggregate pin')
            names = {c[0] for c in CALLERS}
            rows = [r for r in PROBE['relocations'](obj) if r[0] in names]
            expected = {(c[0], c[2], c[3], 0, TARGET) for c in CALLERS}
            require(len(rows) == 8 and {(r[0], r[1], r[2], r[3], r[5]['name']) for r in rows} == expected, 'caller relocation inventory')
            for caller, _, _, _, _, raw in CALLERS:
                require(obj.data(obj.byname[caller]) == bytes.fromhex(raw), 'input caller bytes ' + caller)
            indices = {obj.byname[x['name']]['index'] for x in case['sections']}
            symtab = next(s for s in obj.sections if s['type'] == 2)
            syms = obj.symbol_tables[symtab['index']]
            targets = [(i, s) for i, s in enumerate(syms) if s['index'] in indices and s['info'] >> 4 == 1]
            require(len(targets) == 13 and all(r[4] in {i for i, _ in targets} for r in rows), 'TX ownership')
            raw = bytearray(obj.raw)
            for i, _ in targets:
                pos = symtab['offset'] + i * 16
                struct.pack_into('<I', raw, pos + 4, 0)
                struct.pack_into('<H', raw, pos + 14, 0)
            (d / 'projected.o').write_bytes(raw)
            args = [tool('llvm-objcopy')]
            for caller, *_ in CALLERS:
                args += ['--only-section=' + caller, '--only-section=.rela' + caller]
            run(args + ['projected.o', 'caller.o'], d)
            caller_obj = ELF(d / 'caller.o')
            projected = PROBE['relocations'](caller_obj)
            require(len(projected) == 8 and {(r[0], r[1], r[2], r[3], r[5]['name']) for r in projected} == expected and all(r[5]['index'] == 0 for r in projected), 'projected relocations')
            for caller, _, _, _, _, raw in CALLERS:
                require(caller_obj.data(caller_obj.byname[caller]) == bytes.fromhex(raw), 'projected bytes ' + caller)
            require(not any(x['name'] in caller_obj.byname for x in case['sections']), 'original TX section retained')
            cpp = 'cpp' in name
            flags = [*common, '-x', 'c++' if cpp else 'c', '-std=c++17' if cpp else '-std=c11'] + (['-fno-exceptions'] if cpp else [])
            for source, out in [(COMPAT['SOURCE'], 'tx.o'), (COMPAT['RAM'], 'ram.o')]:
                run([tool('clang'), *flags, '-c', source, '-o', out], d)
            txobj, ramobj = ELF(d / 'tx.o'), ELF(d / 'ram.o')
            COMPAT['check_symbols'](txobj, COMPAT['projected'](case))
            PROBE['check_ram_relocations'](txobj, False)
            rs = ramobj.byname['.bss.tsl9_tx_storage']
            syms = [s for s in ramobj.symbols if s['name'] == COMPAT['NAME']]
            require((rs['type'], rs['size'], rs['alignment']) == (8, 2124, 4) and len(syms) == 1 and (syms[0]['index'], syms[0]['value'], syms[0]['size'], syms[0]['info'], syms[0]['other']) == (rs['index'], 0, 2124, 17, 0), 'RAM object')
            ld = [tool('ld.lld'), '--no-undefined', '--no-relax', '-T', 'layout.ld']
            run(ld + ['caller.o', 'ram.o', '-o', 'missing.elf'], d, 'undefined symbol: ' + TARGET)
            run(ld + ['caller.o', 'tx.o', '-o', 'missing-ram.elf'], d, 'undefined symbol: ' + COMPAT['NAME'])
            run(ld + ['caller.o', 'tx.o', 'ram.o', '-o', 'linked.elf'], d)
            outputs = validate(ELF(d / 'linked.elf'), image)
            (d / 'wrong.ld').write_text(layout.replace('.tx 0x8a56', '.tx 0x8a58'), encoding='ascii')
            run([tool('ld.lld'), '--no-undefined', '--no-relax', '-T', 'wrong.ld', 'caller.o', 'tx.o', 'ram.o', '-o', 'wrong.elf'], d)
            wrong = ELF(d / 'wrong.elf')
            c = CALLERS[0]
            require(decode(wrong.data(wrong.byname['.caller0'])[c[2]:c[2]+2], c[1]+c[2], c[3], c[4]) == 0x8a58, 'moved target control')
            reject(wrong, image, c[0])
            predicate = lambda owner, off, kind, sym: owner == c[0] and off == c[2] and kind == c[3] and sym['name'] == TARGET
            PROBE['mutate_relocation'](caller_obj, d / 'plus-one.o', predicate, 'addend')
            PROBE['mutate_relocation'](ELF(d / 'plus-one.o'), d / 'mutant.o', predicate, 'addend')
            mutant_rows = PROBE['relocations'](ELF(d / 'mutant.o'))
            mutated = {(r[0], r[1], r[2], r[3], r[5]['name']) for r in mutant_rows}
            require(len(mutant_rows) == 8 and mutated == (expected - {(c[0], c[2], c[3], 0, TARGET)}) | {(c[0], c[2], c[3], 2, TARGET)}, 'mutant relocation inventory')
            run(ld + ['mutant.o', 'tx.o', 'ram.o', '-o', 'mutant.elf'], d)
            mutant = ELF(d / 'mutant.elf')
            require(decode(mutant.data(mutant.byname['.caller0'])[c[2]:c[2]+2], c[1]+c[2], c[3], c[4]) == 0x8a58, 'mutant target control')
            reject(mutant, image, c[0])
            results[name] = {'callers': outputs, 'controls': ['missing TX', 'missing RAM', 'moved target', 'one relocation addend +2']}
    print(json.dumps({'passed': True, 'status': 'SAVED_AGGREGATE_EXTRACTION_SYNTHETIC_LAYOUT_ONLY', 'results': results}, indent=2))

if __name__ == '__main__':
    main()
