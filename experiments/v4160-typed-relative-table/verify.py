#!/usr/bin/env python3
"""Compile and link a typed table at its reference address; leave no image behind."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x1a6a4
TARGETS = (0x1452e, 0x1453e, 0x1454a, 0x1473e, 0x14748)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def section(path):
    data = path.read_bytes()
    require(data[:7] == b'\x7fELF\x01\x01\x01', 'not little-endian ELF32')
    require(struct.unpack_from('<H', data, 18)[0] == 243, 'not RISC-V')
    shoff = struct.unpack_from('<I', data, 32)[0]
    entsize, count, names = struct.unpack_from('<HHH', data, 46)
    require(entsize == 40 and count > 0 and names < count, 'bad section header table')
    require(shoff + entsize * count <= len(data), 'truncated section headers')
    headers = [struct.unpack_from('<10I', data, shoff + entsize * i) for i in range(count)]
    ns = headers[names]
    require(ns[4] + ns[5] <= len(data), 'truncated section names')
    strings = data[ns[4]:ns[4] + ns[5]]
    found = [s for s in headers if s[0] < len(strings) and strings[s[0]:].split(b'\0', 1)[0] == b'.table']
    require(len(found) == 1, 'expected one table section')
    s = found[0]
    require(s[1] == 1 and s[2] & 7 == 2 and s[3] == BASE and s[5] == 20, 'table type, flags, address or size mismatch')
    require(s[4] + s[5] <= len(data), 'truncated table')
    return data[s[4]:s[4] + s[5]]

def verify_table(table, reference):
    require(len(reference) == 20 and table == reference, '20-byte reference mismatch')
    require(tuple(BASE + x for x in struct.unpack('<5i', table)) == TARGETS, 'decoded target mismatch')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args()
    clang, linker = (args.tool_dir / name for name in ('clang.exe', 'ld.lld.exe'))
    image = IMAGE.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == SHA, 'reference identity mismatch')
    reference = image[BASE - 0x8000:BASE - 0x8000 + 20]
    with tempfile.TemporaryDirectory(prefix='tsl9-typed-table-') as tmp:
        tmp = Path(tmp)
        obj, elf, layout = (tmp / name for name in ('table.o', 'table.elf', 'layout.ld'))
        layout.write_text('SECTIONS { .table 0x1a6a4 : { KEEP(*(.rodata.relative_table)) } }\n', encoding='ascii')
        def build(language, standard, mutation=None):
            flags = [] if mutation is None else [f'-DTARGET{mutation}={TARGETS[mutation] + 2}']
            subprocess.run([str(clang), '--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32',
                            '-ffreestanding', '-x', language, '-std=' + standard, *flags,
                            '-c', str(HERE / 'table.c'), '-o', str(obj)], check=True, capture_output=True)
            subprocess.run([str(linker), '--no-relax', '-T', str(layout), str(obj), '-o', str(elf)], check=True, capture_output=True)
            return section(elf)
        for language, standard in (('c', 'c11'), ('c++', 'c++17')):
            original = build(language, standard)
            verify_table(original, reference)
            for i in range(5):
                changed = build(language, standard, i)
                require(all((changed[4*j:4*j+4] != original[4*j:4*j+4]) == (i == j) for j in range(5)), 'mutation affected wrong entry')
                try:
                    verify_table(changed, reference)
                except ValueError:
                    pass
                else:
                    raise ValueError('mutated target accepted')
            print(f'{language}: PASS: 20 bytes and 5 decoded targets; 5 mutations rejected')
    print('Static data only; no candidate image written.')

if __name__ == '__main__':
    main()
