#!/usr/bin/env python3
"""Verify the relocated loop address ADDs in two pinned offline images."""
import argparse
import hashlib
import json
from pathlib import Path

BASE, LO, HI, SIZE = 0x8000, 0x8b0a, 0x8b6c, 76800
HASHES = ('602881604e3c6a4bcf2642fc4433f90451975aa5724262ad0e46a5c192331dbd',
          '719bf4f239f7ee5ef815e2d666de2a2439777ffb3936a2b105c4707a7351eda4')
PCS = (0x8b5a, 0x8b1c)
BYTES = (bytes.fromhex('3388b700'), bytes.fromhex('3388f500'))


def decode_add(raw):
    if len(raw) != 4:
        raise ValueError('ADD length')
    word = int.from_bytes(raw, 'little')
    if word & 0x7f != 0x33 or (word >> 12) & 7 != 0 or (word >> 25) & 127 != 0:
        raise ValueError('not RV32 ADD')
    return (word >> 7 & 31, word >> 15 & 31, word >> 20 & 31)


def check(ref, candidate):
    if (decode_add(ref), decode_add(candidate)) != ((16, 15, 11), (16, 11, 15)):
        raise ValueError('ADD operand mismatch')
    if (ref, candidate) != BYTES:
        raise ValueError('ADD bytes mismatch')


def verify(paths):
    windows = []
    for path, expected in zip(paths, HASHES):
        data = path.read_bytes()
        if len(data) != SIZE:
            raise ValueError('image size mismatch')
        window = data[LO-BASE:HI-BASE]
        if hashlib.sha256(window).hexdigest() != expected:
            raise ValueError('window digest mismatch')
        windows.append(window)
    raw = [w[pc-LO:pc-LO+4] for w, pc in zip(windows, PCS)]
    check(*raw)
    return {'passed': True, 'images': [
        {'path': str(p), 'window_sha256': h, 'pc': hex(pc), 'bytes': b.hex(),
         'rd_rs1_rs2': decode_add(b)}
        for p, h, pc, b in zip(paths, HASHES, PCS, raw)],
        'scope': 'one relocated ADD per image; equal input registers assumed',
        'reference_authenticated': False, 'target_executed': False,
        'full_behavior_equivalence_proved': False, 'flashable_proved': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify((args.reference, args.candidate)), indent=2))
