#!/usr/bin/env python3
"""Offline original-coordinate RISC-V byte and relocation experiment."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER = ROOT / 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
TOOL_DIR = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
        'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_SHA = 'e4316f094430edd9183ba185ea0cc5a521358d31baadfefe0e1e7daca638d237'
READER_SHA = '2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15'
BASE, ADDR, WITNESS = 0x8000, 0x81ee, 0x2000bed5
FUNC, FLAG = 'tsl9_81ee', 'tsl9_81ee_byte'
REFERENCE = bytes.fromhex('17450020034575ce8280')
WRONG = bytes.fromhex('17550020034575ce8280')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, digest):
    data = path.read_bytes()
    need(sha(data) == digest, 'hash mismatch: ' + str(path))
    return data


def reader_class():
    data = pinned(READER, READER_SHA)
    namespace = {'__name__': 'pinned_reader'}
    exec(compile(data, str(READER), 'exec'), namespace)
    return namespace['ELF']


def reference(binary):
    need(len(binary) == 76800 and sha(binary) == BIN_SHA, 'BIN length/hash')
    window = binary[ADDR - BASE:ADDR - BASE + 10]
    need(window == REFERENCE, 'BIN window')
    need(decode(window, ADDR) == WITNESS, 'BIN decoded target')
    return window


def decode(code, pc):
    need(len(code) == 10, 'instruction length')
    u = int.from_bytes(code[:4], 'little')
    i = int.from_bytes(code[4:8], 'little')
    # AUIPC a0, imm20; LBU a0, imm12(a0); C.JR ra.
    need((u & 0xfff) == 0x517 and (i & 0xfffff) == 0x54503 and
         code[8:] == b'\x82\x80', 'instruction shape/return')
    low = i >> 20
    low -= 0x1000 if low & 0x800 else 0
    return (pc + (u & 0xfffff000) + low) & 0xffffffff


def relocated(symbol):
    delta = symbol - ADDR
    hi = (delta + 0x800) >> 12
    lo = delta - (hi << 12)
    need(0 <= hi < 1 << 20 and -2048 <= lo <= 2047, 'relocation range')
    return ((hi << 12) | 0x517).to_bytes(4, 'little') + (((lo & 0xfff) << 20) | 0x54503).to_bytes(4, 'little') + b'\x82\x80'


def check_code(code, symbol):
    need(code == relocated(symbol), 'linked bytes')
    need(decode(code, ADDR) == symbol, 'linked decoded address')


def symbol(elf, name):
    matches = [s for s in elf.symbols if s['name'] == name]
    need(len(matches) == 1, 'symbol count: ' + name)
    return matches[0]


def common(elf, kind):
    # ELF e_flags=1: RVC, soft-float ABI; the pinned reader validates ELF32/LE/RISC-V.
    need(elf.header[0] == kind and elf.header[3] == 0 and elf.header[6] == 1,
         'ELF type/entry/ABI flags')
    need(not any(s['type'] in (9, 11, 19) for s in elf.sections), 'unsupported ELF sections')
    tables = [s for s in elf.sections if s['type'] == 2]
    need(len(tables) == 1, 'symbol table count')
    table = tables[0]
    need(table['entsize'] == 16 and table['size'] >= 16 and
         table['size'] == 16 * len(elf.symbols) and
         table['link'] < len(elf.sections) and elf.sections[table['link']]['type'] == 3,
         'symbol table shape')
    need(elf.slice(table['offset'], 16) == bytes(16), 'STN_UNDEF symbol 0 must be all zero')
    leaf = elf.section('.leaf')
    address = 0 if kind == 1 else ADDR
    need((leaf['type'], leaf['flags'], leaf['address'], leaf['size']) == (1, 6, address, 10),
         'leaf section shape')
    fn = symbol(elf, FUNC)
    need((fn['value'], fn['size'], fn['info'], fn['other'], fn['section']) ==
         (address, 10, 0x12, 0, leaf['index']), 'function identity')
    return leaf


def check_object(elf):
    leaf = common(elf, 1)
    need(not elf.program_headers, 'object program headers')
    code = elf.data(leaf)
    decode(code, 0)
    need(code == bytes.fromhex('17050000034505008280'), 'unrelocated instruction bytes')
    flag = symbol(elf, FLAG)
    need((flag['value'], flag['size'], flag['info'], flag['other'], flag['section']) ==
         (0, 0, 0x10, 0, 0), 'undefined data symbol')
    need(all(s['index'] == 0 or s['section'] != 0 or s['index'] == flag['index']
             for s in elf.symbols), 'unexpected undefined symbol')
    rs = [s for s in elf.sections if s['type'] == 4]
    need(len(rs) == 1 and rs[0]['info'] == leaf['index'] and rs[0]['size'] == 24,
         'RELA section')
    need(len(elf.relocations) == 2, 'relocation count')
    hi, lo = elf.relocations
    need((hi['section'], hi['offset'], hi['type'], hi['symbol'], hi['addend']) ==
         (leaf['index'], 0, 23, flag['index'], 0), 'PCREL_HI20')
    need((lo['section'], lo['offset'], lo['type'], lo['addend']) ==
         (leaf['index'], 4, 24, 0), 'PCREL_LO12_I')
    need(0 <= lo['symbol'] < len(elf.symbols), 'anchor index')
    anchor = elf.symbols[lo['symbol']]
    need((anchor['index'], anchor['info'], anchor['other'], anchor['section'], anchor['value'], anchor['size']) ==
         (lo['symbol'], 0, 0, leaf['index'], hi['offset'], 0), 'LO12 anchor')
    return {'hi': hi, 'lo': lo, 'symbol': flag['name'], 'anchor': anchor['name']}


def check_exec(elf, value):
    leaf = common(elf, 2)
    need(all(s['address'] + s['size'] <= 0x100000000
             for s in elf.sections if s['flags'] & 2), 'alloc section VMA overflow')
    need(not any(s['index'] != leaf['index'] and s['flags'] & 2 and s['size'] and
                 s['address'] < leaf['address'] + leaf['size'] and
                 leaf['address'] < s['address'] + s['size'] for s in elf.sections),
         'alloc section overlaps leaf')
    need(not any(p[0] == 1 for p in elf.program_headers), 'PT_LOAD')
    need(not any(s['type'] == 4 and s['size'] for s in elf.sections) and
         not elf.relocations, 'remaining relocations')
    need(all(s['index'] == 0 or s['section'] != 0 for s in elf.symbols), 'undefined symbol')
    flag = symbol(elf, FLAG)
    need((flag['value'], flag['size'], flag['info'], flag['other'], flag['section']) ==
         (value, 0, 0x10, 0, 0xfff1), 'ABS data witness')
    return elf.data(leaf)


def check_matrix(cases):
    expected = {(lang, case) for lang in ('c11', 'c++17') for case in ('positive', 'wrong_address')}
    need(len(cases) == 4 and {(x['language'], x['case']) for x in cases} == expected,
         'empty/incomplete case matrix')


def run(command):
    result = subprocess.run([str(x) for x in command], capture_output=True, text=True)
    need(result.returncode == 0, 'command failed: ' + repr([str(x) for x in command]) +
         '\n' + result.stdout + result.stderr)
    return result.stdout + result.stderr


def main():
    source = pinned(HERE / 'candidate.c', SOURCE_SHA)
    window = reference(BIN.read_bytes())
    need(relocated(WITNESS) == REFERENCE and relocated(WITNESS + 0x1000) == WRONG,
         'relocation expectations')
    ELF = reader_class()
    tools = {name: TOOL_DIR / name for name in PINS}
    for name, path in tools.items():
        pinned(path, PINS[name])
    versions = {name: run([path, '--version']) for name, path in tools.items()}
    report = {'bin_sha256': BIN_SHA, 'bin_length': 76800, 'base': hex(BASE),
              'reference': window.hex(), 'decoded_target': hex(decode(window, ADDR)),
              'source_sha256': sha(source), 'reader_sha256': READER_SHA,
              'python': sys.version, 'optimize': sys.flags.optimize,
              'tool_paths': {k: str(v) for k, v in tools.items()}, 'tool_hashes': PINS,
              'tool_versions': versions, 'cases': []}
    with tempfile.TemporaryDirectory(prefix='81ee-', dir=HERE) as td:
        temp = Path(td)
        snapshot = temp / 'candidate.c'
        snapshot.write_bytes(source)
        need(snapshot.read_bytes() == source, 'source snapshot')
        for language, standard in [('c', 'c11'), ('c++', 'c++17')]:
            obj = temp / (standard + '.o')
            cmd = [tools['clang.exe'], '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                   '-mabi=ilp32', '-mcmodel=medany', '-mno-relax', '-fno-pic', '-ffreestanding',
                   '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables',
                   '-Oz', '-Wall', '-Wextra', '-Werror', '-x', language, '-std=' + standard,
                   '-c', snapshot, '-o', obj]
            run(cmd)
            obj_bytes = obj.read_bytes()
            object_elf = ELF(obj_bytes)
            reloc = check_object(object_elf)
            object_symtab = next(s for s in object_elf.sections if s['type'] == 2)
            for label, value in [('positive', WITNESS), ('wrong_address', WITNESS + 0x1000)]:
                script = temp / (standard + '-' + label + '.ld')
                image = temp / (standard + '-' + label + '.elf')
                layout = 'PHDRS { none PT_NULL; }\n%s = 0x%x;\nSECTIONS { .leaf 0x%x : { *(.leaf) } :none }\n' % (FLAG, value, ADDR)
                script.write_text(layout, encoding='ascii')
                link = [tools['ld.lld.exe'], '--no-relax', '-T', script, '-o', image, obj]
                run(link)
                image_bytes = image.read_bytes()
                final_elf = ELF(image_bytes)
                code = check_exec(final_elf, value)
                final_symtab = next(s for s in final_elf.sections if s['type'] == 2)
                check_code(code, value)
                need(code == (window if label == 'positive' else WRONG), 'case bytes')
                report['cases'].append({'language': standard, 'case': label, 'witness': hex(value),
                                        'compile': [str(x).replace(str(temp), '<temp>') for x in cmd],
                                        'link': [str(x).replace(str(temp), '<temp>') for x in link],
                                        'script': layout, 'object_sha256': sha(obj_bytes),
                                        'elf_sha256': sha(image_bytes), 'relocations': reloc,
                                        'object_e_flags': object_elf.header[6], 'elf_e_flags': final_elf.header[6],
                                        'object_symbol0': object_elf.slice(object_symtab['offset'], 16).hex(),
                                        'elf_symbol0': final_elf.slice(final_symtab['offset'], 16).hex(),
                                        'bytes': code.hex(), 'matches_bin': code == window})
    check_matrix(report['cases'])
    report['passed'] = True
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(1)
