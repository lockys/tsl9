#!/usr/bin/env python3
"""Report every differing TX byte; reads only the 280-byte windows, never flashes."""
import argparse
import hashlib
import json
from pathlib import Path

BASE, LO, HI, SIZE = 0x8000, 0x8a56, 0x8b6e, 76800
REF_HASH = '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b'
CAND_HASH = '8b129d84cbd65062315ec8197f7cbabb0eae7a4dfec4dca5bf39861851a525b9'
RANGES = ((0x8a7f, 0x8a81), (0x8ad3, 0x8ad5), (0x8b11, 0x8b12),
          (0x8b13, 0x8b5c), (0x8b5d, 0x8b6c))
# Instruction-level source attribution, not a claim of byte-level semantic equivalence.
AREAS = ((0x8a7e, 0x8a82, 'first_gate_compiler_register_choice'),
         (0x8ad2, 0x8ad6, 'record_multiply_operand_order'),
         (0x8b10, 0x8b14, 'loop_branch_layout'),
         (0x8b14, 0x8b6c, 'loop_and_tail_layout_unproved'))


def attribute(ref, candidate, ref_hash=REF_HASH, cand_hash=CAND_HASH):
    if len(ref) != HI-LO or len(candidate) != HI-LO:
        raise ValueError('wrong TX window length')
    if hashlib.sha256(ref).hexdigest() != ref_hash or hashlib.sha256(candidate).hexdigest() != cand_hash:
        raise ValueError('TX window digest mismatch')
    expected = {x for lo, hi in RANGES for x in range(lo, hi)}
    actual = {LO+i for i, (a, b) in enumerate(zip(ref, candidate)) if a != b}
    if actual != expected:
        raise ValueError('TX difference set mismatch')
    rows = []
    for address in sorted(actual):
        matches = [name for lo, hi, name in AREAS if lo <= address < hi]
        if len(matches) != 1:
            raise ValueError('difference missing or ambiguous attribution')
        rows.append({'address': f'0x{address:04x}', 'reference': f'{ref[address-LO]:02x}',
                     'candidate': f'{candidate[address-LO]:02x}', 'area': matches[0]})
    return {'different_bytes': len(rows), 'bytes': rows, 'reference_window_sha256': ref_hash,
            'candidate_window_sha256': cand_hash, 'reference_authenticated': False,
            'behavior_equivalence_proved': False, 'hardware_validated': False}


def window(path):
    if path.stat().st_size != SIZE:
        raise ValueError('image size mismatch')
    with path.open('rb') as f:
        f.seek(LO-BASE)
        return f.read(HI-LO)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(attribute(window(args.reference), window(args.candidate)), indent=2))
