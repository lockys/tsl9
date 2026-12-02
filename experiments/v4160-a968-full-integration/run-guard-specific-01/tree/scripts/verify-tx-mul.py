#!/usr/bin/env python3
"""Decode a fixed pair of TX MUL instructions from offline image windows."""
import argparse
import hashlib
import json
from pathlib import Path

BASE, LO, HI, PC, SIZE = 0x8000, 0x8a56, 0x8b6e, 0x8ad2, 76800
REF_HASH = '3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b'
CAND_HASH = '8b129d84cbd65062315ec8197f7cbabb0eae7a4dfec4dca5bf39861851a525b9'
REF_BYTES = bytes.fromhex('b307f602')
CAND_BYTES = bytes.fromhex('b387c702')


def decode_mul(data):
    if len(data) != 4:
        raise ValueError('instruction length')
    word = int.from_bytes(data, 'little')
    if (word & 0x7f, (word >> 12) & 7, (word >> 25) & 0x7f) != (0x33, 0, 1):
        raise ValueError('not RV32 MUL opcode/funct')
    return {'rd': (word >> 7) & 31, 'rs1': (word >> 15) & 31, 'rs2': (word >> 20) & 31}


def verify_instructions(ref, candidate):
    r, c = decode_mul(ref), decode_mul(candidate)
    if r != {'rd': 15, 'rs1': 12, 'rs2': 15} or c != {'rd': 15, 'rs1': 15, 'rs2': 12}:
        raise ValueError('unexpected MUL registers')
    if ref != REF_BYTES or candidate != CAND_BYTES:
        raise ValueError('instruction bytes mismatch')
    return {'reference': {'bytes': ref.hex(), **r}, 'candidate': {'bytes': candidate.hex(), **c}}


def read_window(path, expected_hash):
    if path.stat().st_size != SIZE:
        raise ValueError('image size mismatch')
    with path.open('rb') as stream:
        stream.seek(LO - BASE)
        data = stream.read(HI - LO)
    if len(data) != HI - LO or hashlib.sha256(data).hexdigest() != expected_hash:
        raise ValueError('window digest mismatch')
    return data


def verify(ref_path, candidate_path):
    ref = read_window(ref_path, REF_HASH)
    candidate = read_window(candidate_path, CAND_HASH)
    offset = PC - LO
    return {'address': hex(PC), 'instructions': verify_instructions(ref[offset:offset+4], candidate[offset:offset+4]),
            'reference_window_sha256': REF_HASH, 'candidate_window_sha256': CAND_HASH,
            'full_behavior_equivalence_proved': False, 'target_execution': False, 'flashable': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.reference, args.candidate), indent=2))
