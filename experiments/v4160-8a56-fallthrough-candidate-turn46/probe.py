"""Offline field decode and immutable-file guards; no C or target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c'
CANDIDATE = HERE / 'candidate.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: 'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08',
        CANDIDATE: 'ac9e692909e756e4fbd1bba9d1751f02ff0a892f7ee88c6c79269066b4586be1'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def decode(raw):
    need(len(raw) >= 2, 'truncated')
    h = int.from_bytes(raw[:2], 'little')
    if h & 0xe003 == 0x0001:
        rd = h >> 7 & 31
        imm = ((h >> 12 & 1) << 5) | (h >> 2 & 31)
        return ('addi', rd, rd, imm - 64 if imm & 32 else imm, 2)
    if h & 0xe003 == 0xc002:
        return ('swsp', h >> 2 & 31, 2, ((h >> 9 & 15) << 2) | ((h >> 7 & 3) << 6), 2)
    if h & 0xf003 == 0x8002:
        return ('mv', h >> 7 & 31, h >> 2 & 31, 2)
    need(len(raw) >= 4, 'truncated word')
    w = int.from_bytes(raw[:4], 'little')
    need(w & 127 == 3 and w >> 12 & 7 == 5, 'unsupported instruction')
    imm = w >> 20
    return ('lhu', w >> 7 & 31, w >> 15 & 31, imm - 4096 if imm & 2048 else imm, 4)


EXPECTED = [('addi',2,2,-32,2), ('swsp',8,2,24,2), ('swsp',9,2,20,2),
            ('swsp',18,2,16,2), ('swsp',19,2,12,2), ('swsp',1,2,28,2),
            ('lhu',14,3,150,4), ('mv',18,10,2), ('mv',8,13,2),
            ('mv',9,12,2), ('mv',19,11,2)]


def validate(data):
    need(len(data) == 76800, 'BIN length')
    pc, rows = 0x8a5e, []
    for expected in EXPECTED:
        raw = data[pc - 0x8000:pc - 0x8000 + 4]
        actual = decode(raw)
        need(actual == expected, 'fields at %#x' % pc)
        rows.append({'pc': hex(pc), 'bytes': raw[:actual[-1]].hex(), 'fields': actual})
        pc += actual[-1]
    need(pc == 0x8a76, 'end boundary')
    return rows


def run(args=()):
    snapshots, hashes, errors, evidence = {}, {}, [], None
    try:
        for path, pin in PINS.items():
            try:
                raw = path.read_bytes()
                snapshots[path] = raw
                hashes[str(path)] = {'pre': hashlib.sha256(raw).hexdigest()}
                need(hashes[str(path)]['pre'] == pin, 'pre pin ' + path.name)
            except Exception as exc:
                errors.append(str(exc))
        if args:
            errors.append('arguments unsupported')
        if not errors:
            try:
                evidence = validate(snapshots[BIN])
            except Exception as exc:
                errors.append(str(exc))
    finally:
        for path, pin in PINS.items():
            try:
                raw = path.read_bytes()
                hashes.setdefault(str(path), {})['post'] = hashlib.sha256(raw).hexdigest()
                need(hashes[str(path)]['post'] == pin, 'post pin ' + path.name)
                need(path in snapshots and snapshots[path] == raw, 'pre/post drift ' + path.name)
            except Exception as exc:
                errors.append(str(exc))
    return {'passed': False, 'static_checks_passed': not errors, 'errors': errors,
            'sha256': hashes, 'evidence': evidence if not errors else None,
            'source_correspondence': 'unknown', 'execution': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'errors': [str(exc)]}))
    sys.exit(1)
