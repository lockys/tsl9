#!/usr/bin/env python3
"""Bounded static field checks against the pinned decoded image."""
import sys
# Without isolation, shadowed standard-library modules cannot be trusted, so
# fail before importing them or reading any files; snapshots are intentionally omitted.
if not sys.flags.isolated:
    print('{"passed":false,"local_checks_passed":false,"local_checks":{"isolated":false},"error":"run with -I"}')
    raise SystemExit(1)

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
SPECS = ((0xa146, '83c7010b'), (0xa14a, '13971700'),
         (0xa14e, '97170100'), (0xa152, '9387a79f'),
         (0xa156, 'ba97'), (0xa158, '83d70700'),
         (0x1ab48, '9600b4006aff4cff'))


def snapshot(path):
    try:
        data = path.read_bytes()
        return {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                'bytes': {hex(a): data[a-BASE:a-BASE+len(bytes.fromhex(h))].hex()
                          for a, h in SPECS}}
    except OSError as exc:
        return {'error': str(exc)}


def decode(raw):
    """Decode only these six bounded encodings; reject everything else."""
    n = len(raw)
    w = int.from_bytes(raw, 'little')
    width = 2 if w & 3 != 3 else 4
    if n != width:
        raise ValueError('instruction width')
    if width == 2:
        fields = {'opcode': w & 3, 'funct4': (w >> 12) & 15,
                  'rd_rs1': (w >> 7) & 31, 'rs2': (w >> 2) & 31}
        if fields != {'opcode': 2, 'funct4': 9, 'rd_rs1': 15, 'rs2': 14}:
            raise ValueError('not selected c.add')
        return {'kind': 'c.add', 'width': width, **fields}
    opcode = w & 127
    rd, f3, rs1 = (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
    if opcode == 0x17:
        return {'kind': 'auipc', 'width': width, 'opcode': opcode, 'rd': rd,
                'imm': w & 0xfffff000}
    imm = (w >> 20) & 0xfff
    imm = imm - 4096 if imm & 2048 else imm
    if opcode == 3 and f3 in (4, 5):
        return {'kind': 'lbu' if f3 == 4 else 'lhu', 'width': width,
                'opcode': opcode, 'rd': rd, 'funct3': f3, 'rs1': rs1, 'imm': imm}
    if opcode == 0x13 and f3 == 0:
        return {'kind': 'addi', 'width': width, 'opcode': opcode, 'rd': rd,
                'funct3': f3, 'rs1': rs1, 'imm': imm}
    if opcode == 0x13 and f3 == 1:
        return {'kind': 'slli', 'width': width, 'opcode': opcode, 'rd': rd,
                'funct3': f3, 'rs1': rs1, 'shamt': (w >> 20) & 31,
                'funct7': (w >> 25) & 127}
    raise ValueError('unsupported instruction')


# One bit in each encoded field, including instruction-length/opcode bits.
MUTATIONS = ((1, 1 << 7, 1 << 12, 1 << 15, 1 << 20),
             (1, 1 << 7, 1 << 12, 1 << 15, 1 << 20, 1 << 25),
             (1, 1 << 7, 1 << 12),
             (1, 1 << 7, 1 << 12, 1 << 15, 1 << 20),
             (1, 1 << 12, 1 << 7, 1 << 2),
             (1, 1 << 7, 1 << 12, 1 << 15, 1 << 20))

EXPECTED = [
    dict(kind='lbu', width=4, opcode=3, rd=15, funct3=4, rs1=3, imm=176),
    dict(kind='slli', width=4, opcode=19, rd=14, funct3=1, rs1=15, shamt=1, funct7=0),
    dict(kind='auipc', width=4, opcode=23, rd=15, imm=0x11000),
    dict(kind='addi', width=4, opcode=19, rd=15, funct3=0, rs1=15, imm=-1542),
    dict(kind='c.add', width=2, opcode=2, funct4=9, rd_rs1=15, rs2=14),
    dict(kind='lhu', width=4, opcode=3, rd=15, funct3=5, rs1=15, imm=0),
]


def run(path):
    before = snapshot(path)
    checks = {'isolated': bool(sys.flags.isolated)}
    decoded = []
    error = None
    try:
        checks['pin'] = before.get('size') == 76800 and before.get('sha256') == PIN
        for (addr, expected), fields, masks in zip(SPECS[:6], EXPECTED, MUTATIONS):
            actual = before.get('bytes', {}).get(hex(addr), '')
            checks[f'bytes_{addr:x}'] = actual == expected
            try:
                got = decode(bytes.fromhex(actual))
                decoded.append(got)
                checks[f'fields_{addr:x}'] = got == fields
                negatives = []
                for mask in masks:
                    mutated = (int.from_bytes(bytes.fromhex(actual), 'little') ^ mask).to_bytes(len(bytes.fromhex(actual)), 'little')
                    try:
                        negatives.append(decode(mutated) != fields)
                    except ValueError:
                        negatives.append(True)
                checks[f'mutation_{addr:x}'] = all(negatives)
            except ValueError:
                checks[f'fields_{addr:x}'] = False
                checks[f'mutation_{addr:x}'] = False
        checks['source_first_8_bytes'] = before.get('bytes', {}).get('0x1ab48') == SPECS[6][1]
        checks['pc_relative_base'] = (len(decoded) == 6 and
                                      0xa14e + decoded[2]['imm'] + decoded[3]['imm'] == 0x1ab48)
    except Exception as exc:
        error = str(exc)
        checks['internal'] = False
    after = snapshot(path)
    checks['unchanged'] = before == after and 'error' not in before
    return {'passed': False, 'local_checks_passed': all(checks.values()), 'local_checks': checks, 'pin': PIN,
            'before': before, 'after': after, 'decoded': decoded, 'error': error}


def main():
    if len(sys.argv) not in (1, 3) or (len(sys.argv) == 3 and sys.argv[1] != '--bin'):
        try:
            before = snapshot(IMAGE)
        finally:
            after = snapshot(IMAGE)
        print(json.dumps({'passed': False, 'local_checks_passed': False, 'local_checks': {'arguments': False},
                          'before': before, 'after': after,
                          'error': 'usage: proof.py [--bin PATH]'}))
        return 1
    result = run(Path(sys.argv[2]) if len(sys.argv) == 3 else IMAGE)
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
