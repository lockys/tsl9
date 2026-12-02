#!/usr/bin/env python3
"""Check fresh C/C++ images against each other and bounded reference regions; never flash."""
import argparse
import hashlib
import json
from pathlib import Path

BASE = 0x8000
SIZE = 76800
EXPECTED = '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'
SPANS = ((0x8000, 0x14056), (0x14c8a, 0x1a69c), (0x1a6a0, 0x1ac00))
EXPECTED_RANGES = ((0x8a7f, 0x8a81), (0x8ad3, 0x8ad5), (0x8b11, 0x8b12),
                   (0x8b13, 0x8b5c), (0x8b5d, 0x8b6c))


def verify(c_path, cpp_path, reference_path):
    images = [p.read_bytes() for p in (c_path, cpp_path)]
    if any(len(b) != SIZE or hashlib.sha256(b).hexdigest() != EXPECTED for b in images):
        raise ValueError('Candidate size or digest mismatch')
    if images[0] != images[1]:
        raise ValueError('C/C++ mismatch')
    if reference_path.stat().st_size != SIZE:
        raise ValueError('Reference size mismatch')
    differences = []
    with reference_path.open('rb') as f:
        for lo, hi in SPANS:
            f.seek(lo - BASE)
            ref = f.read(hi - lo)
            if len(ref) != hi - lo:
                raise ValueError('Short reference read')
            differences.extend(lo + i for i, (a, b) in enumerate(zip(images[0][lo-BASE:hi-BASE], ref)) if a != b)
    ranges = []
    for address in differences:
        if ranges and ranges[-1][1] == address:
            ranges[-1][1] += 1
        else:
            ranges.append([address, address + 1])
    if tuple(map(tuple, ranges)) != EXPECTED_RANGES:
        raise ValueError('Reference region differences changed')
    return {'passed': True, 'candidate_sha256': EXPECTED, 'reference_bytes_checked': sum(b-a for a,b in SPANS),
            'different_bytes': len(differences), 'different_ranges': ranges, 'excluded_reference_bytes_read': False,
            'reference_authenticated': False, 'hardware_validated': False, 'flashable_proved': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--c', type=Path, required=True)
    parser.add_argument('--cpp', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.c, args.cpp, args.reference), sort_keys=True))
