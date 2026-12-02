#!/usr/bin/env python3
"""Bounded raw RISC-V operand-field checks; not a candidate equivalence proof."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def decode(raw):
    if len(raw) not in (2, 4):
        raise ValueError('instruction length')
    w = int.from_bytes(raw, 'little')
    if w & 3 != 3:
        if len(raw) != 2:
            raise ValueError('compressed width')
        rd, rs2 = (w >> 7) & 31, (w >> 2) & 31
        if w & 0xf003 == 0x8002 and rd and rs2:
            return ('c.mv', rd, rs2, 2)
        if w & 0xe003 == 0x4001 and rd:
            return ('c.li', rd, signed(((w >> 12 & 1) << 5) | rs2, 6), 2)
        raise ValueError('unsupported compressed instruction')
    if len(raw) != 4 or w & 0x1f == 0x1f:
        raise ValueError('word width')
    rd = w >> 7 & 31
    if w & 127 == 0x17:
        return ('auipc', rd, signed(w >> 12, 20) << 12, 4)
    if w & 127 == 0x13 and (w >> 12 & 7) in (0, 7):
        return ('addi' if w >> 12 & 7 == 0 else 'andi', rd,
                w >> 15 & 31, signed(w >> 20, 12), 4)
    raise ValueError('unsupported instruction')


# Fixed PCs and field expectations from the separate instruction records, not decoded dynamically.
EXPECTED = {
    0x14066: ('c.mv', 9, 10, 2),
    0x140ec: ('andi', 11, 13, 255, 4),
    0x140f0: ('c.mv', 10, 12, 2),
    0x1417a: ('andi', 11, 13, 255, 4),
    0x1417e: ('c.mv', 10, 12, 2),
    0x140f8: ('auipc', 10, 0, 4),
    0x140fc: ('addi', 10, 10, -368, 4),
    0x14188: ('auipc', 10, 0, 4),
    0x1418c: ('addi', 10, 10, -512, 4),
    0x1410a: ('c.li', 10, 0, 2),
    0x1419a: ('c.li', 10, 0, 2),
    0x14114: ('c.li', 12, 1, 2),
    0x14116: ('addi', 11, 0, 174, 4),
    0x1411a: ('c.mv', 10, 9, 2),
    0x141a0: ('addi', 11, 0, 173, 4),
    0x141a4: ('c.mv', 10, 9, 2),
}


def check_one(data, pc, expected):
    off, width = pc - BASE, expected[-1]
    if off < 0 or off + width > len(data):
        raise ValueError('instruction bounds at %#x' % pc)
    actual = decode(data[off:off + width])
    if actual != expected:
        raise ValueError('fields at %#x: %r != %r' % (pc, actual, expected))


def check_fields(data):
    for pc, expected in EXPECTED.items():
        check_one(data, pc, expected)
    for upper, lower in ((0x140f8, 0x140fc), (0x14188, 0x1418c)):
        u, i = (decode(data[p - BASE:p - BASE + 4]) for p in (upper, lower))
        if u[1] != i[1] or u[1] != i[2] or upper + u[2] + i[3] != 0x13f88:
            raise ValueError('PC-relative pair at %#x' % upper)


def negative_controls(data):
    for pc, expected in EXPECTED.items():
        kind = expected[0]
        bits = {'c.mv': (0, 2, 7, 12, 13), 'c.li': (0, 2, 7, 12, 13),
                'auipc': (0, 7, 12, 31), 'addi': (0, 7, 12, 15, 20, 31),
                'andi': (0, 7, 12, 15, 20, 31)}[kind]
        for bit in bits:
            changed = bytearray(data)
            changed[pc - BASE + bit // 8] ^= 1 << (bit % 8)
            try:
                check_one(changed, pc, expected)
            except ValueError:
                continue
            raise ValueError('mutation accepted at %#x bit %d' % (pc, bit))


def snapshot():
    try:
        data = BIN.read_bytes()
        return {'path': str(BIN), 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    except Exception as exc:
        return {'path': str(BIN), 'error': str(exc)}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    before = snapshot()
    checks, errors = {}, []
    try:
        if argv:
            raise ValueError('unexpected arguments')
        data = BIN.read_bytes()
        checks['identity'] = len(data) == 76800 and hashlib.sha256(data).hexdigest() == PIN
        if not checks['identity']:
            raise ValueError('BIN identity mismatch')
        check_fields(data)
        checks['operand_fields'] = True
        negative_controls(data)
        checks['negative_controls'] = True
    except Exception as exc:
        errors.append(str(exc))
    finally:
        after = snapshot()
        checks['inputs_unchanged'] = before == after and 'error' not in before
        if not checks['inputs_unchanged']:
            errors.append('input snapshot unavailable or changed')
    local = not errors and all(checks.get(k) is True for k in
                               ('identity', 'operand_fields', 'negative_controls', 'inputs_unchanged'))
    print(json.dumps({'passed': False, 'local_checks_passed': local, 'checks': checks,
                      'errors': errors, 'input_before': before, 'input_after': after}, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
