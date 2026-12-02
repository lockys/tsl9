#!/usr/bin/env python3
"""Static RV32 decode of one bounded fallthrough; never executes the image."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: 'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08'}
BASE = 0x8000


def need(condition, message):
    if not condition:
        raise ValueError(message)


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(raw, pc):
    need(len(raw) >= 2, 'truncated instruction')
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 != 3:
        rd = (h >> 7) & 31
        imm = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
        if h & 0xe003 == 0x6001:
            need(rd not in (0, 2) and imm != 0, 'invalid c.lui')
            return ('c.lui', rd, imm, 2)
        if h & 0xe003 == 0x0001:
            need(rd != 0 and imm != 0, 'unsupported c.addi hint')
            return ('c.addi', rd, imm, 2)
        raise ValueError('unsupported compressed instruction')
    need(h & 31 != 31 and len(raw) >= 4, 'truncated or unsupported length')
    w = int.from_bytes(raw[:4], 'little')
    op, f = w & 127, (w >> 12) & 7
    if op == 0x63 and f in (0, 1, 4, 5, 6, 7):
        imm = signed(((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
                     ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1, 13)
        return ({0: 'beq', 1: 'bne', 4: 'blt', 5: 'bge', 6: 'bltu', 7: 'bgeu'}[f],
                (w >> 15) & 31, (w >> 20) & 31, imm, pc + imm, 4)
    raise ValueError('unsupported 32-bit instruction')


# Independent transcription; immediates on compressed instructions are signed six-bit fields.
EXPECTED = [
    (0x8a76, '6310a702', ('bne', 14, 10, 32, 0x8a96, 4)),
    (0x8a7a, 'c167', ('c.lui', 15, 16, 2)),
    (0x8a7c, 'f917', ('c.addi', 15, -2, 2)),
    (0x8a7e, '630cf700', ('beq', 14, 15, 24, 0x8a96, 4)),
]


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    source.decode('utf-8')  # Context only, not evidence of a mapping.
    rows = []
    for pc, expected_raw, expected_fields in EXPECTED:
        off = pc - BASE
        need(off >= 0 and off + len(bytes.fromhex(expected_raw)) <= len(data), 'address bounds')
        fields = decode(data[off:off + 4], pc)
        raw = data[off:off + fields[-1]].hex()
        need(fields == expected_fields and raw == expected_raw, 'instruction mismatch at %#x' % pc)
        rows.append({'pc': hex(pc), 'raw': raw, 'fields': fields})
    need(all(EXPECTED[i][0] + EXPECTED[i][2][-1] == EXPECTED[i+1][0]
             for i in range(len(EXPECTED)-1)), 'noncontiguous instruction boundary')
    return {'source_correspondence': 'unknown', 'reachability': 'unknown',
            'entry_condition': 'if x14 equals x10 at 0x8a76',
            'branch': rows[0], 'fallthrough': rows[1:],
            'semantics': ['x15 = 0x00010000', 'x15 = (x15 - 2) mod 2^32',
                          'if x14 == x15 branch to 0x8a96; otherwise continue at 0x8a82'],
            'external_inputs': 'unconstrained', 'execution': False}


def run(args=()):
    snapshots, hashes, errors, evidence = {}, {}, [], None
    try:
        for path, digest in PINS.items():
            try:
                raw = path.read_bytes()
                snapshots[path] = raw
                hashes[str(path)] = {'pre': hashlib.sha256(raw).hexdigest()}
                need(hashes[str(path)]['pre'] == digest, 'pre pin ' + path.name)
            except Exception as exc:
                errors.append(str(exc))
        if args:
            errors.append('arguments unsupported')
        if not errors:
            try:
                evidence = validate(snapshots[BIN], snapshots[SOURCE])
            except Exception as exc:
                errors.append(str(exc))
    finally:
        for path, digest in PINS.items():
            try:
                raw = path.read_bytes()
                hashes.setdefault(str(path), {})['post'] = hashlib.sha256(raw).hexdigest()
                need(hashes[str(path)]['post'] == digest, 'post pin ' + path.name)
                need(path in snapshots and raw == snapshots[path], 'post drift or missing pre ' + path.name)
            except Exception as exc:
                errors.append(str(exc))
    return {'passed': False, 'static_checks_passed': not errors,
            'error': '; '.join(errors) if errors else None, 'sha256': hashes,
            'evidence': evidence if not errors else None, 'execution': False, 'hardware': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'error': str(exc), 'evidence': None}))
    sys.exit(1)
