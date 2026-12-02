#!/usr/bin/env python3
"""Pinned static subrange survey; deliberately not a continuation model."""
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EXPECTED = bytes.fromhex('''
83 47 81 02 03 47 91 02 50 10 a2 07 42 07 ba 97 03 47 71 02
95 45 05 45 ba 97 03 47 a1 02 62 07 ba 97 3e da 03 47 d1 02
83 47 c1 02 42 07 a2 07 ba 97 03 47 b1 02 ba 97 03 47 e1 02
62 07 ba 97 3e dc ef 30 7f cc
''')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run():
    data = BIN.read_bytes()
    require(len(data) == 76800, 'BIN length mismatch')
    require(hashlib.sha256(data).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN hash mismatch')
    window = data[0xc5a0:0xc5e6]
    require(window == EXPECTED, 'pinned bytes mismatch')
    # Only this bounded prefix is decoded here. The remainder is unverified.
    for offset, expected_rd, expected_imm in ((0, 15, 40), (4, 14, 41)):
        word = int.from_bytes(window[offset:offset + 4], 'little')
        opcode, rd, funct3 = word & 0x7f, (word >> 7) & 31, (word >> 12) & 7
        rs1, imm = (word >> 15) & 31, (word >> 20) & 0xfff
        require((opcode, rd, funct3, rs1, imm) == (3, expected_rd, 4, 2, expected_imm), 'prefix field mismatch')
        print(f'{0x145a0 + offset:05x}: {window[offset:offset+4].hex()} opcode={opcode:#x} rd=x{rd} funct3={funct3} rs1=x{rs1} imm={imm}: lbu x{rd}, {imm}(x{rs1})')
    print('pinned [0x145a0,0x145e6); decoded prefix [0x145a0,0x145a8) only')


if __name__ == '__main__':
    try:
        run()
    except (OSError, ValueError) as exc:
        print(f'survey error: {exc}', file=sys.stderr)
    print('passed: false; incomplete survey, no continuation model', file=sys.stderr)
    sys.exit(1)
