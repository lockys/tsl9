#!/usr/bin/env python3
"""Bounded offline instruction decoding, without execution or state simulation."""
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


def need(ok, message):
    if not ok:
        raise ValueError(message)


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def decode(raw, pc):
    need(len(raw) >= 2, 'truncated instruction')
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 != 3:
        if h & 0xe003 == 0x6001:
            rd = (h >> 7) & 31
            imm = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
            need(rd not in (0, 2) and imm != 0, 'unsupported c.lui')
            return ('c.lui', rd, imm, 2)
        raise ValueError('unsupported compressed instruction')
    need(h & 31 != 31 and len(raw) >= 4, 'truncated or unsupported length')
    w = int.from_bytes(raw[:4], 'little')
    op, f = w & 127, (w >> 12) & 7
    rd, rs1, rs2 = (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x63 and f in (0, 1, 4, 5, 6, 7):
        imm = signed(((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
                     ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1, 13)
        return ({0: 'beq', 1: 'bne', 4: 'blt', 5: 'bge', 6: 'bltu', 7: 'bgeu'}[f],
                rs1, rs2, imm, pc + imm, 4)
    if op == 3 and f == 5:
        return ('lhu', rd, rs1, signed(w >> 20, 12), 4)
    raise ValueError('unsupported 32-bit instruction')


# Independently transcribed from the little-endian instruction encodings.
EXPECTED = [(0x8a76, '6310a702', ('bne', 14, 10, 32, 0x8a96, 4)),
            (0x8a7a, 'c167', ('c.lui', 15, 16, 2)),
            (0x8a96, '83d7a109', ('lhu', 15, 3, 154, 4))]


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    source.decode('utf-8')  # Context only; no claimed source mapping.
    rows = []
    for pc, raw_expected, fields_expected in EXPECTED:
        off = pc - BASE
        need(off >= 0 and off + len(bytes.fromhex(raw_expected)) <= len(data), 'address bounds')
        fields = decode(data[off:off + 4], pc)
        raw = data[off:off + fields[-1]].hex()
        need(raw == raw_expected and fields == fields_expected, 'instruction mismatch at %#x' % pc)
        rows.append({'pc': hex(pc), 'raw': raw, 'fields': fields})
    need(rows[0]['fields'][4] == 0x8a96 and 0x8a76 + rows[0]['fields'][-1] == 0x8a7a,
         'successor boundary mismatch')
    return {'source_correspondence': 'unknown', 'branch': rows[0],
            'if_x14_equals_x10_fallthrough': rows[1], 'if_x14_differs_from_x10_taken': rows[2],
            'reachability': 'unknown', 'gp_and_stack_effects': 'unknown'}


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
