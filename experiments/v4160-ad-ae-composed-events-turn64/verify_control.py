#!/usr/bin/env python3
"""Static field checks for a deliberately limited set of control instructions."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def decode(raw, pc):
    if len(raw) not in (2, 4):
        raise ValueError('instruction length')
    w = int.from_bytes(raw, 'little')
    if w & 3 != 3:
        if len(raw) != 2 or w & 0xe003 not in (0xc001, 0xe001):
            raise ValueError('unsupported compressed instruction')
        imm = ((w >> 12 & 1) << 8) | ((w >> 10 & 3) << 3) | ((w >> 5 & 3) << 6) | ((w >> 3 & 3) << 1) | ((w >> 2 & 1) << 5)
        imm = signed(imm, 9)
        return ('c.beqz' if w & 0xe000 == 0xc000 else 'c.bnez', 8 + (w >> 7 & 7), 0, imm, pc + imm, 2)
    if len(raw) != 4:
        raise ValueError('truncated word')
    if w & 127 == 0x6f:
        imm = ((w >> 31 & 1) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
        imm = signed(imm, 21)
        return ('jal', w >> 7 & 31, imm, pc + imm, 4, pc + 4)
    if w & 127 == 0x63 and (w >> 12 & 7) in (0, 1):
        imm = ((w >> 31 & 1) << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
        imm = signed(imm, 13)
        return ('beq' if w >> 12 & 7 == 0 else 'bne', w >> 15 & 31, w >> 20 & 31, imm, pc + imm, 4)
    raise ValueError('unsupported instruction')

# Independent fixed expectations: opcode, operands, signed displacement, target, width, and JAL link PC.
EXPECTED = {
    0x140e0: ('beq', 11, 15, 154, 0x1417a, 4),
    0x140e8: ('bne', 11, 15, -46, 0x140ba, 4),
    0x140f2: ('jal', 1, -44544, 0x92f2, 4, 0x140f6),
    0x14180: ('jal', 1, -44686, 0x92f2, 4, 0x14184),
    0x14100: ('jal', 1, -45136, 0x90b0, 4, 0x14104),
    0x14104: ('jal', 1, -48986, 0x81aa, 4, 0x14108),
    0x1410c: ('jal', 1, -41500, 0x9ef0, 4, 0x14110),
    0x14110: ('jal', 1, -24324, 0xe20c, 4, 0x14114),
    0x1411c: ('jal', 1, -438, 0x13f66, 4, 0x14120),
    0x14190: ('jal', 1, -45280, 0x90b0, 4, 0x14194),
    0x14194: ('jal', 1, -49130, 0x81aa, 4, 0x14198),
    0x1419c: ('jal', 1, -41644, 0x9ef0, 4, 0x141a0),
    0x141a6: ('jal', 1, -410, 0x1400c, 4, 0x141aa),
    0x14184: ('bne', 10, 0, -236, 0x14098, 4),
    0x14108: ('c.beqz', 10, 0, 12, 0x14114, 2),
    0x14198: ('c.beqz', 10, 0, 8, 0x141a0, 2),
}

def check_one(data, pc, expected):
    offset = pc - BASE
    width = expected[-2] if expected[0] == 'jal' else expected[-1]
    if offset < 0 or offset + width > len(data):
        raise ValueError('instruction bounds at %#x' % pc)
    actual = decode(data[offset:offset + width], pc)
    if actual != expected:
        raise ValueError('fields at %#x: %r != %r' % (pc, actual, expected))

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
        identity = len(data) == 76800 and hashlib.sha256(data).hexdigest() == PIN
        checks['identity'] = identity
        if not identity:
            raise ValueError('BIN identity mismatch')
        for pc, expected in EXPECTED.items():
            check_one(data, pc, expected)
        checks['control_fields'] = True
        # Direct per-field mutations, never through identity verification.
        for pc, expected in EXPECTED.items():
            bits = (2, 7, 12, 15, 20, 25, 31) if expected[0] in ('beq', 'bne') else ((2, 7, 12, 21, 31) if expected[0] == 'jal' else (2, 7, 10, 12, 13))
            for bit in bits:
                changed = bytearray(data)
                changed[pc - BASE + bit // 8] ^= 1 << (bit % 8)
                try:
                    check_one(changed, pc, expected)
                except ValueError:
                    continue
                raise ValueError('mutation accepted at %#x bit %d' % (pc, bit))
        checks['negative_controls'] = True
    except Exception as exc:
        errors.append(str(exc))
    finally:
        after = snapshot()
        checks['inputs_unchanged'] = before == after and 'error' not in before
        if not checks['inputs_unchanged']:
            errors.append('input snapshot unavailable or changed')
    local_checks_passed = not errors and all(checks.get(k) is True for k in ('identity', 'control_fields', 'negative_controls', 'inputs_unchanged'))
    # Control-field checks alone cannot establish candidate correctness.
    result = {'passed': False, 'local_checks_passed': local_checks_passed, 'checks': checks, 'errors': errors, 'input_before': before, 'input_after': after}
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1

if __name__ == '__main__':
    sys.exit(main())
