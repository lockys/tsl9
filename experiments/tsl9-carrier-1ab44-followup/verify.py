#!/usr/bin/env python3
"""Offline byte witness, finite prefix model and deliberately overinclusive raw scan."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
PREFIX = bytes.fromhex('03c8850013780802631f081a83c805000948638408010145828003a845008d68938828900358080042081358080163181801b707040003a347148547028313870100585303570700e317e8fc03d7a50083d7a102e311f7fc')


def classify(w):
    if (w >> 15) & 31 != 3:
        return None
    op, funct = w & 127, (w >> 12) & 7
    if op == 0x23 and funct in (0, 1, 2):
        imm = ((w >> 25) << 5) | ((w >> 7) & 31)
        imm -= 4096 if imm & 2048 else 0
        if imm < 40 and imm + (1 << funct) > 36:
            return 'store'
    if op == 0x13 and funct == 0:
        imm = w >> 20
        imm -= 4096 if imm & 2048 else 0
        if 33 <= imm < 40:
            return 'near_address'
        if imm == 0 and (w >> 7) & 31:
            return 'gp_copy'
    return None


def verify(data, pin=True):
    if len(data) != 76800 or (pin and hashlib.sha256(data).hexdigest() != PIN):
        raise ValueError('reference identity')
    def at(addr, size):
        return data[addr-BASE:addr-BASE+size]
    if at(0x888c, len(PREFIX)) != PREFIX:
        raise ValueError('callback prefix')
    if at(0x1ab84, 4) != bytes.fromhex('44ab0100') or at(0x1ab44, 4) != bytes.fromhex('f1ff0000'):
        raise ValueError('initial pointer or carrier')
    hits = {'store': [], 'near_address': [], 'gp_copy': []}
    # All halfword-aligned starts, including data and overlapping 32-bit windows.
    for i in range(0, len(data)-3, 2):
        kind = classify(int.from_bytes(data[i:i+4], 'little'))
        if kind:
            hits[kind].append(BASE+i)
    if hits != {'store': [], 'near_address': [], 'gp_copy': [0x87fc, 0x88ca, 0x8fc8, 0x186c2]}:
        raise ValueError('raw scan hits changed')
    return hits


def prefix(permission, typ, attr_uuid, pointed_uuid, handle, expected_handle):
    # Only the witnessed pre-frame branches, under valid readable pointers.
    if permission & 32:
        return 'return8'
    if typ != 2:
        return 'return0'
    if attr_uuid == 0x2902:
        return 'ccc_tail'
    if attr_uuid != pointed_uuid or handle != expected_handle:
        return 'return0'
    return 'enter_88e4'


def tests(data):
    assert prefix(32, 2, 0xfff1, 0xfff1, 1, 1) == 'return8'
    assert prefix(0, 1, 0xfff1, 0xfff1, 1, 1) == 'return0'
    assert prefix(0, 2, 0x2902, 0xfff1, 1, 2) == 'ccc_tail'
    assert prefix(0, 2, 0xfff0, 0xfff1, 1, 1) == 'return0'
    assert prefix(0, 2, 0xfff1, 0xfff1, 1, 2) == 'return0'
    assert prefix(0, 2, 0xfff1, 0xfff1, 1, 1) == 'enter_88e4'
    def store(off, f):
        imm = off & 4095
        return ((imm >> 5) << 25) | (3 << 15) | (f << 12) | ((imm & 31) << 7) | 0x23
    for off, f, expected in [(33,2,'store'),(32,2,None),(39,0,'store'),(40,0,None),(35,1,'store')]:
        assert classify(store(off, f)) == expected
    for addr in [0x888c, 0x88ba, 0x88d0, 0x88d4, 0x88e0, 0x1ab84, 0x1ab44, 0x1ab46]:
        changed = bytearray(data); changed[addr-BASE] ^= 1
        try:
            verify(changed, pin=False)
        except ValueError:
            continue
        raise AssertionError(f'local mutation accepted {addr:#x}')
    changed = bytearray(data); changed[0] ^= 1
    try:
        verify(changed)
    except ValueError:
        return
    raise AssertionError('identity mutation accepted')


if __name__ == '__main__':
    image = IMAGE.read_bytes()
    result = verify(image)
    tests(image)
    print(json.dumps({'sha256': PIN, 'scan_range': '[0x8000,0x1ac00)', 'raw_hits': {k:[hex(x) for x in v] for k,v in result.items()}, 'prefix_cases': 6, 'local_mutations_rejected': 8, 'identity_mutations_rejected': 1, 'target_executed': False}, indent=2))
