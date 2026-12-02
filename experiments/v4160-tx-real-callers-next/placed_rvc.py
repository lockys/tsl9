#!/usr/bin/env python3
"""More saved callers, strict synthetic placed links; no firmware image produced."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PROBE = runpy.run_path(str(ROOT / 'experiments/v4160-symbolic-direct-full-next/strip_tx_probe.py'))
SURVEY, COMPAT = PROBE['SURVEY'], PROBE['COMPAT']
ELF = runpy.run_path(str(COMPAT['PARSER']))['ELF']
BASE = ROOT / 'experiments/v4160-a968-formal-sandbox/run-02/aggregate-baseline'
CALLERS = [
    ('.text.tsl9_filter_emit_8358', 0x8358, 16, '83c6240003552400500089069305000c0120', 'fd25'),
    ('.text.tsl9_callback_completion_block_840c', 0x840c, 16, '5a9903552900930624000a869305000c0120', '2d2d'),
]
TARGET = 'tsl9_filter_external_8a56'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def tool(name):
    path = TOOLS / (name + '.exe')
    require(path.is_file(), 'missing tool: ' + str(path))
    return str(path)

def run(args, cwd, failure=None):
    p = subprocess.run([str(x) for x in args], cwd=cwd, capture_output=True, text=True)
    require((p.returncode == 0) if failure is None else (p.returncode != 0 and failure in p.stderr),
            'unexpected tool result: ' + ' '.join(map(str, args)) + '\n' + p.stderr[-3000:])
    return p

def decode(raw, pc):
    require(len(raw) == 2, 'not C.JAL length')
    h = int.from_bytes(raw, 'little')
    require(h & 0xe003 == 0x2001, 'not RV32 C.JAL')
    imm = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 |
           ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 |
           ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 |
           ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
    return pc + (imm - 4096 if imm & 2048 else imm)


def decoder_tests():
    for raw, expected in [('0120', 0), ('01b0', -2048), ('fd2f', 2046), ('fdbf', -2)]:
        # Convert C.J examples to C.JAL when needed.
        h = (int.from_bytes(bytes.fromhex(raw), 'little') & ~0xe000) | 0x2000
        require(decode(h.to_bytes(2, 'little'), 0x1000) == 0x1000 + expected, 'decoder test ' + raw)
    for raw in [bytes(), bytes([1]), bytes([1, 32, 0]), bytes.fromhex('01a0')]:
        try:
            decode(raw, 0)
        except ValueError:
            continue
        raise ValueError('decoder accepted invalid instruction')


def validate_link(linked, image):
    require(linked.kind == 2, 'linked ELF type')
    sec = linked.byname['.caller']
    output = linked.data(sec)
    require(sec['address'] == ADDRESS and len(output) == len(bytes.fromhex(INPUT_HEX)), 'caller placement')
    require(decode(output[OFFSET:OFFSET + 2], ADDRESS + OFFSET) == 0x8a56, 'decoded linked C.JAL destination')
    tx = linked.byname['.tx']
    target = [s for s in linked.symbols if s['name'] == TARGET]
    require(len(target) == 1 and target[0]['index'] == tx['index'] and target[0]['value'] == 0x8a56, 'TX target placement')
    original = image[ADDRESS - 0x8000:ADDRESS - 0x8000 + len(output)]
    require(original[OFFSET:OFFSET + 2].hex() == EXPECTED, 'expected BIN instruction')
    require(output == original, 'caller BIN mismatch')
    require(decode(original[OFFSET:OFFSET + 2], ADDRESS + OFFSET) == 0x8a56, 'decoded original C.JAL destination')
    require((tx['address'], tx['size'], tx['type']) == (0x8a56, 280, 1) and linked.data(tx) == image[0xa56:0xb6e], 'TX BIN mismatch')
    ram = linked.byname['.ram']
    require((ram['address'], ram['size'], ram['type']) == (0x2000b18c, 2124, 8), 'linked RAM')
    symbols = [s for s in linked.symbols if s['name'] == COMPAT['NAME']]
    require(len(symbols) == 1 and (symbols[0]['index'], symbols[0]['value'], symbols[0]['size'], symbols[0]['info'], symbols[0]['other']) == (ram['index'], 0x2000b18c, 2124, 17, 0), 'linked RAM symbol')
    return output


def expect_destination_rejection(linked, image):
    try:
        validate_link(linked, image)
    except ValueError as exc:
        require(str(exc) == 'decoded linked C.JAL destination', 'wrong validation rejection: ' + str(exc))
    else:
        raise ValueError('incorrect destination accepted')


def main():
    decoder_tests()
    survey = SURVEY['survey'](BASE)
    require(len(survey['cases']) == 4, 'expected four aggregates')
    image = COMPAT['IMAGE'].read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN pin')
    tree = ast.parse(COMPAT['PROFILE'].read_text(encoding='utf-8'))
    assignments = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assignments['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assignments['common']), '<profile>', 'eval'), env)
    layout = '''PHDRS { diagnostic PT_NULL; }
SECTIONS {
 .caller CALLER_ADDRESS : { KEEP(*(CALLER_SECTION)) } :NONE
 .tx 0x8a56 : SUBALIGN(1) { KEEP(*(.text.tx)) } :NONE
 .ram 0x2000b18c (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) } :NONE
}
'''
    layout = layout.replace('CALLER_ADDRESS', hex(ADDRESS)).replace('CALLER_SECTION', CALLER)
    results = {}
    with tempfile.TemporaryDirectory(prefix='tx-real-caller-') as tmp:
        d = Path(tmp).resolve()
        require(not d.is_relative_to(ROOT.resolve()), 'temporary directory must be outside repository')
        (d / 'layout.ld').write_text(layout, encoding='ascii')
        for name, case in survey['cases'].items():
            obj = ELF(BASE / name)
            require(hashlib.sha256(obj.raw).hexdigest() == case['sha256'], 'aggregate pin')
            records = [r for r in PROBE['relocations'](obj) if r[0] == CALLER]
            require(len(records) == 1 and records[0][1:4] == (OFFSET, 45, 0) and records[0][5]['name'] == TARGET, 'caller relocation')
            require(obj.data(obj.byname[CALLER]) == bytes.fromhex(INPUT_HEX), 'caller input bytes')
            names = {x['name'] for x in case['sections']}
            indices = {obj.byname[n]['index'] for n in names}
            symtab = next(s for s in obj.sections if s['type'] == 2)
            syms = obj.symbol_tables[symtab['index']]
            targets = [(i, s) for i, s in enumerate(syms) if s['index'] in indices and s['info'] >> 4 == 1]
            require(len(targets) == 13 and records[0][4] in {i for i, _ in targets}, 'target ownership')
            raw = bytearray(obj.raw)
            for i, _ in targets:
                pos = symtab['offset'] + i * 16
                struct.pack_into('<I', raw, pos + 4, 0)
                struct.pack_into('<H', raw, pos + 14, 0)
            (d / 'projected.o').write_bytes(raw)
            run([tool('llvm-objcopy'), '--only-section=' + CALLER, '--only-section=.rela' + CALLER, 'projected.o', 'caller.o'], d)
            caller = ELF(d / 'caller.o')
            rows = PROBE['relocations'](caller)
            require(len(rows) == 1 and rows[0][0:4] == (CALLER, OFFSET, 45, 0) and rows[0][5]['name'] == TARGET and rows[0][5]['index'] == 0, 'projected caller relocation')
            require(caller.data(caller.byname[CALLER]) == obj.data(obj.byname[CALLER]), 'projected caller bytes')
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
            linked = ELF(d / 'linked.elf')
            output = validate_link(linked, image)
            # Real link against an intentionally moved section-backed provider.
            wrong = layout.replace('.tx 0x8a56', '.tx 0x8a58')
            (d / 'wrong.ld').write_text(wrong, encoding='ascii')
            run([tool('ld.lld'), '--no-undefined', '--no-relax', '-T', 'wrong.ld', 'caller.o', 'tx.o', 'ram.o', '-o', 'wrong.elf'], d)
            wrong_obj = ELF(d / 'wrong.elf')
            wrong_target = decode(wrong_obj.data(wrong_obj.byname['.caller'])[OFFSET:OFFSET + 2], ADDRESS + OFFSET)
            require(wrong_target == 0x8a58, 'unexpected moved destination')
            expect_destination_rejection(wrong_obj, image)
            # The helper increments by one; apply twice for a linkable aligned addend.
            predicate = lambda owner, off, kind, sym: owner == CALLER and off == OFFSET and kind == 45 and sym['name'] == TARGET
            PROBE['mutate_relocation'](caller, d / 'plus-one.o', predicate, 'addend')
            PROBE['mutate_relocation'](ELF(d / 'plus-one.o'), d / 'mutant.o', predicate, 'addend')
            mutant = ELF(d / 'mutant.o')
            mutant_rows = PROBE['relocations'](mutant)
            require(len(mutant_rows) == 1 and mutant_rows[0][0:4] == (CALLER, OFFSET, 45, 2) and mutant_rows[0][5]['name'] == TARGET, 'mutant addend')
            run(ld + ['mutant.o', 'tx.o', 'ram.o', '-o', 'mutant.elf'], d)
            mutant_linked = ELF(d / 'mutant.elf')
            require(decode(mutant_linked.data(mutant_linked.byname['.caller'])[OFFSET:OFFSET + 2], ADDRESS + OFFSET) == 0x8a58, 'unexpected mutant destination')
            expect_destination_rejection(mutant_linked, image)
            results[name] = {'caller_hex': output.hex(), 'c_jal_target': hex(decode(output[OFFSET:OFFSET + 2], ADDRESS + OFFSET)), 'wrong_target': hex(wrong_target), 'negative': ['missing TX rejected by linker', 'missing RAM rejected by linker', 'moved provider rejected by validator', 'aligned addend +2 rejected by validator']}
    return results

if __name__ == '__main__':
    all_results = {}
    for CALLER, ADDRESS, OFFSET, INPUT_HEX, EXPECTED in CALLERS:
        all_results[CALLER] = main()
    print(json.dumps({'passed': True, 'status': 'SAVED_CALLER_SYNTHETIC_PLACEMENT_ONLY', 'results': all_results, 'limitations': ['Saved aggregate, not a fresh build.', 'Isolated caller edge and synthetic address layout; not aggregate substitution or a full image.', 'No runtime, firmware integration or flashability claim.']}, indent=2))
