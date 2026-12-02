#!/usr/bin/env python3
"""Bounded static decoding of one branch and its two immediate successors."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: 'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08'}
MARKER = ('".Lgatt_ingress_00014738:\\n"\n'
          '    ".4byte 0xb1ef40ef # original PC 0x14738\\n"\n'
          '    ".reloc .Lgatt_ingress_00014738,R_RISCV_JAL,__tsl9v4160_call_8a56\\n"')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(raw, pc):
    need(len(raw) >= 2, 'truncated instruction')
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 != 3:
        # C.ADDI and C.JR; reject hints/reserved variants.
        if h & 0xe003 == 0x0001:
            rd = (h >> 7) & 31
            imm = sign(((h >> 12) & 1) * 32 + ((h >> 2) & 31), 6)
            need(rd != 0 and imm != 0, 'unsupported compressed hint')
            return ('c.addi', rd, imm, 2)
        if h & 0xf07f == 0x8002:
            rs1 = (h >> 7) & 31
            need(rs1 != 0, 'reserved c.jr')
            return ('c.jr', rs1, 2)
        raise ValueError('unsupported compressed instruction')
    need(h & 31 != 31, 'unsupported instruction length')
    need(len(raw) >= 4, 'truncated 32-bit instruction')
    w = int.from_bytes(raw[:4], 'little')
    op, f = w & 127, (w >> 12) & 7
    rs1, rs2 = (w >> 15) & 31, (w >> 20) & 31
    if op == 0x63 and f == 6:
        imm = (((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
               ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1)
        offset = sign(imm, 13)
        return ('bltu', rs1, rs2, offset, pc + offset, 4)
    if op == 0x13 and f == 0:
        return ('addi', (w >> 7) & 31, rs1, sign(w >> 20, 12), 4)
    if op == 0x6f:
        imm = (((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 |
               ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1)
        offset = sign(imm, 21)
        return ('jal', (w >> 7) & 31, offset, pc + offset, 4)
    raise ValueError('unsupported 32-bit instruction')


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    def at(pc):
        offset = pc - 0x8000
        need(0 <= offset and offset + 4 <= len(data), 'address bounds')
        return data[offset:offset + 4]
    need(source.decode('utf-8').replace('\r\n', '\n').count(MARKER) == 1, 'source caller marker')
    expected = [(0x14738, ('jal', 1, -48354, 0x8a56, 4)),
                (0x8a56, ('addi', 15, 0, 1039, 4)),
                (0x8a5a, ('bltu', 15, 13, 274, 0x8b6c, 4)),
                (0x8a5e, ('c.addi', 2, -32, 2)),
                (0x8b6c, ('c.jr', 1, 2))]
    rows = []
    for pc, fields in expected:
        raw = at(pc)
        actual = decode(raw, pc)
        need(actual == fields, 'instruction fields at %#x' % pc)
        rows.append({'pc': hex(pc), 'bytes': raw[:actual[-1]].hex(), 'fields': actual})
    return {'caller': rows[0], 'entry': rows[1], 'branch': rows[2],
            'fallthrough': rows[3], 'taken': rows[4]}


def run(args=()):
    snapshots, errors, result, hashes = {}, [], None, {}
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
                result = validate(snapshots[BIN], snapshots[SOURCE])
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
            'evidence': result if not errors else None, 'execution': False, 'hardware': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'error': str(exc)}))
    sys.exit(1)
