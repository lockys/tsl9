#!/usr/bin/env python3
"""Offline raw RV32 JAL/C.JAL bit-pattern survey, not a disassembler."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, SIZE, TARGET = 0x8000, 76800, 0x82a8
OPAQUE = (0x14056, 0x14c8a)  # historical dispatcher carrier


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode_jal(word, pc):
    if word & 0x7f != 0x6f:
        return None
    imm = ((word >> 31 & 1) << 20 | (word >> 21 & 0x3ff) << 1 |
           (word >> 20 & 1) << 11 | (word >> 12 & 0xff) << 12)
    return ((pc + signed(imm, 21)) & 0xffffffff, (word >> 7) & 31)


def decode_cjal(half, pc):
    if half & 0xe003 != 0x2001:
        return None
    imm = ((half >> 12 & 1) << 11 | (half >> 11 & 1) << 4 |
           (half >> 9 & 3) << 8 | (half >> 8 & 1) << 10 |
           (half >> 7 & 1) << 6 | (half >> 6 & 1) << 7 |
           (half >> 3 & 7) << 1 | (half >> 2 & 1) << 5)
    return ((pc + signed(imm, 12)) & 0xffffffff, 1)


def scan(data):
    rows = []
    for off in range(0, len(data) - 1, 2):
        pc = BASE + off
        for kind, length, decoder in (('C.JAL', 2, decode_cjal), ('JAL', 4, decode_jal)):
            if off + length > len(data):
                continue
            raw = data[off:off + length]
            decoded = decoder(int.from_bytes(raw, 'little'), pc)
            if decoded is not None and decoded[0] == TARGET:
                rows.append(dict(pc=f'0x{pc:x}', bytes=raw.hex(), kind=kind,
                                 target=f'0x{decoded[0]:x}', rd=decoded[1],
                                 target_in_opaque=OPAQUE[0] <= decoded[0] < OPAQUE[1],
                                 pc_in_opaque=OPAQUE[0] <= pc < OPAQUE[1]))
    return rows


def main():
    result = dict(passed=False, bounded_checks_passed=False, target_executed=False)
    try:
        data = BIN.read_bytes()
        if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError('BIN size or SHA-256 mismatch')
        result['candidates'] = scan(data)
        after = BIN.read_bytes()
        if after != data or hashlib.sha256(after).hexdigest() != SHA:
            raise ValueError('BIN changed during survey')
        result.update(bounded_checks_passed=True, bin_sha256=SHA, bin_size=SIZE,
                      pre_post_identical=True)
    except (OSError, ValueError) as exc:
        result['error'] = str(exc)
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
