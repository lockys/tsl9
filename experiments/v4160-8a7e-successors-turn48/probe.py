#!/usr/bin/env python3
"""Bounded static RV32 branch decode; the image is never executed."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000


def need(condition, message):
    if not condition:
        raise ValueError(message)


def instruction(data, pc):
    need(isinstance(pc, int) and pc % 2 == 0, 'unaligned address')
    off = pc - BASE
    need(off >= 0 and off + 2 <= len(data), 'instruction bounds')
    h = int.from_bytes(data[off:off + 2], 'little')
    if h & 3 != 3:
        size = 2
    else:
        need(h & 31 != 31, 'unsupported instruction length')
        size = 4
    need(off + size <= len(data), 'instruction bounds')
    return bytes(data[off:off + size])


def branch(raw, pc):
    need(len(raw) == 4 and pc % 2 == 0, 'branch length or alignment')
    w = int.from_bytes(raw, 'little')
    need(w & 127 == 0x63, 'not a branch')
    names = {0: 'beq', 1: 'bne', 4: 'blt', 5: 'bge', 6: 'bltu', 7: 'bgeu'}
    f = (w >> 12) & 7
    need(f in names, 'reserved branch funct3')
    imm = ((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1
    if imm & 4096:
        imm -= 8192
    return {'op': names[f], 'rs1': (w >> 15) & 31, 'rs2': (w >> 20) & 31,
            'imm': imm, 'target': pc + imm, 'fallthrough': pc + 4}


def validate(data):
    need(len(data) == 76800, 'BIN length')
    pc = 0x8a7e
    raw = instruction(data, pc)
    fields = branch(raw, pc)
    need(raw.hex() == '630cf700' and fields == {'op': 'beq', 'rs1': 14, 'rs2': 15,
         'imm': 24, 'target': 0x8a96, 'fallthrough': 0x8a82}, 'branch mismatch')
    successors = []
    for edge, addr, expected in [('taken', 0x8a96, '83d7a109'),
                                  ('fallthrough', 0x8a82, 'b7070400')]:
        successor = instruction(data, addr)
        need(successor.hex() == expected, 'successor mismatch: ' + edge)
        successors.append({'edge': edge, 'pc': addr, 'raw': successor.hex(), 'length': len(successor)})
    return {'pc': pc, 'raw': raw.hex(), 'branch': fields, 'successors': successors,
            'source_correspondence': 'unknown', 'reachability': 'unknown',
            'condition': 'taken if x14 equals x15; otherwise fallthrough', 'execution': False}


def run(args=()):
    hashes, errors, snapshot, evidence = {}, [], None, None
    try:
        try:
            snapshot = BIN.read_bytes()
            hashes['pre'] = hashlib.sha256(snapshot).hexdigest()
            need(hashes['pre'] == PIN, 'pre pin mismatch')
        except Exception as exc:
            errors.append(str(exc))
        if args:
            errors.append('arguments unsupported')
        if not errors:
            try:
                evidence = validate(snapshot)
            except Exception as exc:
                errors.append(str(exc))
    finally:
        try:
            post = BIN.read_bytes()
            hashes['post'] = hashlib.sha256(post).hexdigest()
            need(hashes['post'] == PIN, 'post pin mismatch')
            need(snapshot is not None and post == snapshot, 'input drift or missing pre snapshot')
        except Exception as exc:
            errors.append(str(exc))
    return {'passed': False, 'static_checks_passed': not errors, 'error': '; '.join(errors) or None,
            'sha256': {str(BIN): hashes}, 'evidence': evidence if not errors else None,
            'execution': False, 'hardware': False}


if __name__ == '__main__':
    try:
        print(json.dumps(run(sys.argv[1:]), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'error': str(exc), 'evidence': None}))
    sys.exit(1)
