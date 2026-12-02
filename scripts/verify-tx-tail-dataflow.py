#!/usr/bin/env python3
"""Pin and inspect the relocated TX loop/tail instructions, without executing them."""
import argparse
import hashlib
import json
from pathlib import Path

BASE, LO, HI, SIZE = 0x8000, 0x8b0a, 0x8b6e, 76800
HASHES = ('e7ce7ec25e09617c75cedd34e4372e5cd743b81b20e3ab96489e457d6ec27cdc', 'e4c1ddceefb7d91b74b10910a55a484a2e488e79d5660303889d35527186c7f1')
# Complete window, including the separate return instruction at 8b6c.
EXPECTED = tuple(bytes.fromhex(s) for s in (
    '13950501418163618504a297a382e70093076042b307f60219040a06f240d2444249b2498545b6972391870023920700938741093e966244b707040003a3070503450600056102833385b400034505003388b70085052a97a302a8001377f70f45b78280',
    '139505014181637f85003385b400034505003388f50085052a97a302a8001377f70ff9bfa297a382e70093076042b387c70219040a06f240d2444249b2498545b69723918700239207000e96130646096244b707040003a3070503450600056102838280'))


def memory_instruction(raw):
    if len(raw) != 4:
        raise ValueError('short instruction')
    w = int.from_bytes(raw, 'little')
    op, f, base = w & 127, (w >> 12) & 7, (w >> 15) & 31
    if op == 3 and f in (0, 1, 2, 4, 5):
        imm = w >> 20
        reg = (w >> 7) & 31
        kind = 'load'
    elif op == 0x23 and f in (0, 1, 2):
        imm = ((w >> 25) << 5) | ((w >> 7) & 31)
        reg = (w >> 20) & 31
        kind = 'store'
    else:
        raise ValueError('unsupported memory instruction')
    imm = imm - 4096 if imm & 0x800 else imm
    return kind, f, reg, base, imm

# Addresses independently identify the actual 32-bit memory operations in each layout.
OPS = (
    ((0x8b16, ('store', 0, 14, 15, 5)), (0x8b32, ('store', 1, 8, 15, 2)),
     (0x8b36, ('store', 1, 0, 15, 4)), (0x8b46, ('load', 2, 6, 15, 80)),
     (0x8b4a, ('load', 4, 10, 12, 0)), (0x8b56, ('load', 4, 10, 10, 0)),
     (0x8b62, ('store', 0, 10, 16, 5))),
    ((0x8b30, ('store', 0, 14, 15, 5)), (0x8b4c, ('store', 1, 8, 15, 2)),
     (0x8b50, ('store', 1, 0, 15, 4)), (0x8b60, ('load', 2, 6, 15, 80)),
     (0x8b64, ('load', 4, 10, 12, 0)), (0x8b18, ('load', 4, 10, 10, 0)),
     (0x8b24, ('store', 0, 10, 16, 5))))


def check(windows):
    if len(windows) != 2:
        raise ValueError('two windows required')
    for side, window in enumerate(windows):
        if window != EXPECTED[side]:
            raise ValueError('instruction sequence mismatch')
        for pc, expected in OPS[side]:
            if memory_instruction(window[pc-LO:pc-LO+4]) != expected:
                raise ValueError('memory operand mismatch at %#x' % pc)
    return True


def verify(paths):
    windows = []
    for path, digest in zip(paths, HASHES):
        image = path.read_bytes()
        if len(image) != SIZE:
            raise ValueError('image size mismatch')
        window = image[LO-BASE:HI-BASE]
        if hashlib.sha256(window).hexdigest() != digest:
            raise ValueError('window digest mismatch')
        windows.append(window)
    check(windows)
    return {'passed': True, 'window': [hex(LO), hex(HI)], 'sha256': list(HASHES),
            'memory_operations': [[{'pc': hex(pc), 'decoded': op} for pc, op in side] for side in OPS],
            'target_executed': False, 'full_equivalence_proved': False, 'flashable_proved': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(verify((args.reference, args.candidate)), indent=2))
