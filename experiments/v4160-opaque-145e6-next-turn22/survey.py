#!/usr/bin/env python3
"""Bounded bit decoding and symbolic dependencies, not an ISA interpreter."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, END = 0x8000, 0x145e2, 0x145ea
# Independently recorded in v4160-145e2-callee-contract/survey.py WINDOWS.
EXPECTED = bytes.fromhex('ef307fcc22579256')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode(raw):
    require(len(raw) == 8, 'slice length')
    w = int.from_bytes(raw[:4], 'little')
    require(w & 0x7f == 0x6f, 'JAL opcode')
    rd = (w >> 7) & 31
    imm = (((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 |
           ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    require(rd == 1, 'JAL rd')
    require(imm == -0xc33a, 'JAL displacement')
    decoded = [{'pc': '0x145e2', 'size': 4, 'op': 'jal', 'rd': rd,
                'displacement': imm, 'target': hex(START + imm), 'link': '0x145e6'}]
    for index, (pc, wanted_rd, wanted_offset) in enumerate(((0x145e6, 14, 40), (0x145e8, 13, 36))):
        h = int.from_bytes(raw[4 + 2 * index:6 + 2 * index], 'little')
        require(h & 3 == 2 and (h >> 13) == 2, f'{pc:x} C.LWSP opcode')
        reg = (h >> 7) & 31
        offset = ((h >> 12) & 1) << 5 | ((h >> 4) & 7) << 2 | ((h >> 2) & 3) << 6
        require(reg != 0 and reg == wanted_rd, f'{pc:x} C.LWSP rd')
        require(offset == wanted_offset, f'{pc:x} C.LWSP displacement')
        decoded.append({'pc': hex(pc), 'size': 2, 'op': 'c.lwsp',
                        'rd': reg, 'base': 2, 'offset': offset})
    return decoded


def main():
    result = {'passed': False, 'target_executed': False, 'bounded_checks_passed': False}
    try:
        data = BIN.read_bytes()
        result['sha256_before'] = hashlib.sha256(data).hexdigest()
        require(len(data) == 76800 and result['sha256_before'] == PIN, 'full BIN pin')
        raw = data[START - BASE:END - BASE]
        require(raw == EXPECTED, 'physical slice mismatch')
        result['slice'] = raw.hex()
        result['instructions'] = decode(raw)
        result['symbolic_dependencies'] = {
            'call': {'link': 'ra = 0x145e6', 'target': '0x82a8',
                     'callee_return': 'unknown; continuation conditional on return to 0x145e6',
                     'callee_memory_effects': 'unknown', 'callee_return_values': 'unknown',
                     'registers_after_call': 'unknown unless explicitly assumed'},
            'continuation': ['x14 = load32_le(M_after_call, sp_after_call + 40)',
                             'x13 = load32_le(M_after_call, sp_after_call + 36)'],
            'assumptions': ['sequential entry at 0x145e2 and return to 0x145e6',
                            'sp_after_call equals caller sp only if explicitly preserved',
                            'readable aligned ordinary little-endian memory, no fault or interference'],
        }
        # Test physical in-memory slice mutations against the specific field guards.
        cases = ((0, 2, 'JAL opcode'), (0, 7, 'JAL rd'), (2, 1, 'JAL displacement'),
                 (4, 0, '145e6 C.LWSP opcode'), (4, 7, '145e6 C.LWSP rd'),
                 (4, 4, '145e6 C.LWSP displacement'),
                 (6, 0, '145e8 C.LWSP opcode'), (6, 7, '145e8 C.LWSP rd'),
                 (6, 4, '145e8 C.LWSP displacement'))
        for byte, bit, expected_error in cases:
            mutant = bytearray(raw)
            mutant[byte] ^= 1 << bit
            try:
                decode(mutant)
            except ValueError as exc:
                require(str(exc) == expected_error, f'wrong mutation rejection: {exc}')
            else:
                raise ValueError('mutation accepted: ' + expected_error)
        result['mutation_checks'] = len(cases)
        result['bounded_checks_passed'] = True
    except (OSError, ValueError) as exc:
        result['error'] = str(exc)
    finally:
        try:
            after = BIN.read_bytes()
            result['sha256_after'] = hashlib.sha256(after).hexdigest()
            result['slice_after'] = after[START - BASE:END - BASE].hex()
            if (len(after) != 76800 or result['sha256_after'] != PIN or
                    result.get('sha256_before') != result['sha256_after'] or
                    after[START - BASE:END - BASE] != EXPECTED):
                result['bounded_checks_passed'] = False
                result['error'] = 'post-read pin mismatch'
        except OSError as exc:
            result['bounded_checks_passed'] = False
            result['error'] = str(exc)
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
