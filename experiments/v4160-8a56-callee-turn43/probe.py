#!/usr/bin/env python3
"""Bounded static decoding; never execute the target."""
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


def need(condition, message):
    if not condition:
        raise ValueError(message)


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def decode(raw, pc):
    need(len(raw) >= 2, 'truncated instruction')
    h = int.from_bytes(raw[:2], 'little')
    need(h & 3 == 3, 'unsupported compressed instruction')
    need(h & 31 != 31, 'unsupported instruction length')
    need(len(raw) >= 4, 'truncated 32-bit instruction')
    w = int.from_bytes(raw[:4], 'little')
    op, rd, f, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x13 and f == 0:
        return ('addi', rd, rs1, signed(w >> 20, 12), 4)
    if op == 0x63 and f in (6, 7):
        imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
        offset = signed(imm, 13)
        return ('bltu' if f == 6 else 'bgeu', rs1, rs2, offset, pc + offset, 4)
    if op == 0x6f:
        imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
        offset = signed(imm, 21)
        return ('jal', rd, offset, pc + offset, 4)
    raise ValueError('unsupported 32-bit instruction')


def validate(data, source):
    need(len(data) == 76800, 'BIN length')
    def at(pc):
        offset = pc - 0x8000
        need(0 <= offset and offset + 4 <= len(data), 'address bounds')
        return data[offset:offset + 4]
    caller = decode(at(0x14738), 0x14738)
    need(caller == ('jal', 1, -48354, 0x8a56, 4), 'caller fields')
    need(source.decode('utf-8').replace('\r\n', '\n').count(MARKER) == 1, 'source caller marker')
    expected = [('addi', 15, 0, 1039, 4), ('bltu', 15, 13, 274, 0x8b6c, 4)]
    rows = []
    pc = 0x8a56
    for fields in expected:
        raw = at(pc)
        actual = decode(raw, pc)
        need(actual == fields, 'callee fields at %#x' % pc)
        rows.append({'pc': hex(pc), 'bytes': raw.hex(), 'fields': actual})
        pc += actual[-1]
    need(rows[-1]['fields'][0] == 'bltu' and pc == 0x8a5e, 'first control transfer')
    return {'caller': {'pc': '0x14738', 'bytes': at(0x14738).hex(), 'fields': caller}, 'entry': rows}


def run(args=()):
    snapshots, errors, result, hashes = {}, [], None, {}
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
    for path, digest in PINS.items():
        try:
            raw = path.read_bytes()
            hashes.setdefault(str(path), {})['post'] = hashlib.sha256(raw).hexdigest()
            need(hashes[str(path)]['post'] == digest, 'post pin ' + path.name)
            need(path in snapshots and raw == snapshots[path], 'post drift or missing pre ' + path.name)
        except Exception as exc:
            errors.append(str(exc))
    return {'passed': False, 'static_checks_passed': not errors, 'error': '; '.join(errors) if errors else None,
            'sha256': hashes, 'evidence': result if not errors else None, 'execution': False, 'hardware': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'error': str(exc)}))
    sys.exit(1)
