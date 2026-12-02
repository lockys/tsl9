#!/usr/bin/env python3
"""Pinned, bounded static instruction decoding; never executes target code."""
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


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(raw, pc):
    need(len(raw) >= 2, 'truncated instruction')
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 == 3:
        need(h & 0x1f != 0x1f and len(raw) >= 4, 'invalid or truncated 32-bit instruction')
        w = int.from_bytes(raw[:4], 'little')
        op, rd, f, rs = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
        if op == 0x17:
            return ('auipc', rd, signed(w & 0xfffff000, 32), 4)
        if op == 0x13 and f == 0:
            return ('addi', rd, rs, signed(w >> 20, 12), 4)
        if op == 0x6f:
            imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
            return ('jal', rd, pc + signed(imm, 21), 4)
        raise ValueError('unsupported 32-bit instruction')
    if h & 0xe003 == 0x4000:
        offset = ((h >> 10) & 7) * 8 + ((h >> 6) & 1) * 4 + ((h >> 5) & 1) * 64
        return ('c.lw', 8 + ((h >> 2) & 7), 8 + ((h >> 7) & 7), offset, 2)
    if h & 0xf07f == 0x8002:
        rs = (h >> 7) & 31
        need(rs != 0, 'reserved c.jr')
        return ('c.jr', rs, 2)
    raise ValueError('unsupported compressed instruction')


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    def at(pc, size):
        offset = pc - BASE
        need(0 <= offset and offset + size <= len(data), 'address bounds')
        return data[offset:offset + size]
    need(decode(at(0x14716, 4), 0x14716) == ('jal', 1, 0x1008a, 4), 'caller fields')
    block = ('".Lgatt_ingress_00014716:\\n"\n'
             '    ".4byte 0x975fb0ef # original PC 0x14716\\n"\n'
             '    ".reloc .Lgatt_ingress_00014716,R_RISCV_JAL,__tsl9v4160_call_1008a\\n"')
    need(source.decode('utf-8').replace('\r\n', '\n').count(block) == 1, 'source caller marker')
    expected = [('auipc', 15, 0x1fffc000, 4), ('addi', 15, 15, -226, 4),
                ('c.lw', 10, 15, 0, 2), ('c.jr', 1, 2)]
    pc = 0x1008a
    rows = []
    for fields in expected:
        actual = decode(at(pc, 4), pc)
        need(actual == fields, 'callee fields at %#x' % pc)
        rows.append({'pc': pc, 'bytes': at(pc, actual[-1]).hex(), 'fields': actual})
        pc += actual[-1]
        if actual[0] in ('jal', 'c.jr'):
            break
    need(pc == 0x10096 and rows[-1]['fields'][0] == 'c.jr', 'first control transfer')
    return rows


def run():
    snapshots = {}
    errors = []
    result = None
    for path, digest in PINS.items():
        try:
            raw = path.read_bytes()
            snapshots[path] = raw
            need(hashlib.sha256(raw).hexdigest() == digest, 'pre pin ' + path.name)
        except Exception as exc:
            errors.append(str(exc))
    if not errors:
        try:
            result = validate(snapshots[BIN], snapshots[SOURCE])
        except Exception as exc:
            errors.append(str(exc))
    for path, digest in PINS.items():
        try:
            raw = path.read_bytes()
            need(hashlib.sha256(raw).hexdigest() == digest, 'post pin ' + path.name)
            if path in snapshots:
                need(raw == snapshots[path], 'post drift ' + path.name)
        except Exception as exc:
            errors.append(str(exc))
        if path not in snapshots:
            errors.append('no comparable pre ' + path.name)
    error = '; '.join(errors) if errors else None
    return {'passed': False, 'static_checks_passed': error is None, 'error': error,
            'instructions': result if error is None else None,
            'conditional_return_pc': '0x1471a', 'execution': False, 'hardware': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'error': str(exc)}))
    sys.exit(1)
