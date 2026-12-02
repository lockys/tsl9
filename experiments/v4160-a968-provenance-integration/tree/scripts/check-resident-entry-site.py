#!/usr/bin/env python3
"""Locate the candidate startup transfer, without executing firmware."""
import argparse
import hashlib
import json
from pathlib import Path

BASE, PC, SIZE = 0x8000, 0x18724, 76800
CANDIDATE_SHA = '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'
REFERENCE_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def inspect(image):
    if len(image) != SIZE:
        raise ValueError('image size')
    raw = image[PC-BASE:PC-BASE+16]
    a, b, csr, j = (int.from_bytes(raw[i:i+4], 'little') for i in range(0, 16, 4))
    # AUIPC t0,imm; ADDI t0,t0,imm; CSRRW x0,mepc,t0; JAL x0,imm.
    if a & 0xfff != 0x297 or b & 0xfffff != 0x28293 or csr != 0x34129073 or j & 0xfff != 0x06f:
        raise ValueError('unexpected instruction or register')
    main = (PC + sign(a & 0xfffff000, 32) + sign(b >> 20, 12)) & 0xffffffff
    immediate = ((j >> 31) << 20) | (((j >> 12) & 0xff) << 12) | (((j >> 20) & 1) << 11) | (((j >> 21) & 0x3ff) << 1)
    resident = (PC + 12 + sign(immediate, 21)) & 0xffffffff
    if (main, resident) != (0x9008, 0x40000):
        raise ValueError('startup target changed')
    return {'site': hex(PC), 'bytes': raw.hex(), 'mepc_value': hex(main),
            'jal_site': hex(PC+12), 'jal_target': hex(resident)}


def verify(candidate, reference):
    outputs = []
    for path, expected in ((candidate, CANDIDATE_SHA), (reference, REFERENCE_SHA)):
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('image digest mismatch')
        outputs.append(inspect(data))
    if outputs[0] != outputs[1]:
        raise ValueError('site mismatch')
    return {'passed': True, 'candidate_sha256': CANDIDATE_SHA, 'reference_sha256': REFERENCE_SHA,
            'site': outputs[0], 'resident_identity_proved': False, 'executed': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.candidate, args.reference), sort_keys=True))
