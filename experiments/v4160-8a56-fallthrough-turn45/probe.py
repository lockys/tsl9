#!/usr/bin/env python3
"""Static, bounded decoding; no execution or machine state model."""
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
        if h & 0xe003 == 0x0001:
            rd = (h >> 7) & 31
            imm = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
            need(rd != 0 and imm != 0, 'unsupported c.addi hint')
            return ('c.addi', rd, rd, imm, 2)
        if h & 0xe003 == 0xc002:
            rs2 = (h >> 2) & 31
            imm = ((h >> 9) & 15) << 2 | ((h >> 7) & 3) << 6
            return ('c.swsp', rs2, 2, imm, 2)
        if h & 0xf003 == 0x8002:
            rd, rs2 = (h >> 7) & 31, (h >> 2) & 31
            need(rd != 0 and rs2 != 0, 'unsupported c.mv')
            return ('c.mv', rd, rs2, 2)
        raise ValueError('unsupported compressed instruction')
    need(h & 31 != 31 and len(raw) >= 4, 'truncated or unsupported instruction length')
    w = int.from_bytes(raw[:4], 'little')
    op, f = w & 127, (w >> 12) & 7
    rd, rs1, rs2 = (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31
    if op == 3 and f == 5:
        return ('lhu', rd, rs1, signed(w >> 20, 12), 4)
    if op == 0x63 and f in (1, 6):
        imm = ((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1
        imm = signed(imm, 13)
        return ('bne' if f == 1 else 'bltu', rs1, rs2, imm, pc + imm, 4)
    raise ValueError('unsupported 32-bit instruction')


EXPECTED = [
    (0x8a5e, ('c.addi', 2, 2, -32, 2)),
    (0x8a60, ('c.swsp', 8, 2, 24, 2)),
    (0x8a62, ('c.swsp', 9, 2, 20, 2)),
    (0x8a64, ('c.swsp', 18, 2, 16, 2)),
    (0x8a66, ('c.swsp', 19, 2, 12, 2)),
    (0x8a68, ('c.swsp', 1, 2, 28, 2)),
    (0x8a6a, ('lhu', 14, 3, 150, 4)),
    (0x8a6e, ('c.mv', 18, 10, 2)),
    (0x8a70, ('c.mv', 8, 13, 2)),
    (0x8a72, ('c.mv', 9, 12, 2)),
    (0x8a74, ('c.mv', 19, 11, 2)),
    (0x8a76, ('bne', 14, 10, 32, 0x8a96, 4)),
]


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    # This source is pinned as context only; it does not cover the target block.
    source.decode('utf-8')
    def at(pc):
        offset = pc - BASE
        need(0 <= offset and offset + 4 <= len(data), 'address bounds')
        return data[offset:offset + 4]
    branch = decode(at(0x8a5a), 0x8a5a)
    need(branch == ('bltu', 15, 13, 274, 0x8b6c, 4), 'source branch mismatch')
    rows, pc = [], 0x8a5e
    for expected_pc, expected in EXPECTED:
        need(pc == expected_pc, 'instruction boundary mismatch')
        raw = at(pc)
        fields = decode(raw, pc)
        need(fields == expected, 'instruction fields at %#x' % pc)
        rows.append({'pc': hex(pc), 'raw': raw[:fields[-1]].hex(), 'fields': fields})
        pc += fields[-1]
    need(rows[-1]['fields'][0] == 'bne' and pc == 0x8a7a, 'missing bounded control transfer')
    return {'source_correspondence': 'unknown',
            'branch': {'pc': '0x8a5a', 'raw': at(0x8a5a).hex(), 'fields': branch},
            'fallthrough': rows}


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
