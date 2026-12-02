#!/usr/bin/env python3
"""Conditional linear RV32C boundary check against the pinned original BIN."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, SIZE = 0x8000, 76800
ENTRY, PC, TARGET = 0x888c, 0x8a48, 0x14056


def walk(data, entry, pc):
    if entry % 2 or pc % 2 or not BASE <= entry <= pc or pc + 4 > BASE + len(data):
        raise ValueError('entry/PC alignment or bounds')
    cur, steps = entry, []
    while cur < pc:
        off = cur - BASE
        if off + 2 > len(data):
            raise ValueError('truncated halfword')
        h = int.from_bytes(data[off:off+2], 'little')
        if h & 3 != 3:
            n = 2
        elif h & 0x1f != 0x1f:
            n = 4
        else:
            raise ValueError('unsupported instruction length')
        if cur + n > pc or off + n > len(data):
            raise ValueError('candidate falls inside instruction or out of bounds')
        steps.append((cur, n))
        cur += n
    return steps


def inspect(data, entry=ENTRY):
    if entry != ENTRY:
        raise ValueError('entry does not match formal source annotation')
    steps = walk(data, entry, PC)
    raw = data[PC-BASE:PC-BASE+4]
    w = int.from_bytes(raw, 'little')
    if w & 0x7f != 0x6f:
        raise ValueError('not JAL')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    disp = imm - (1 << 21) if imm & (1 << 20) else imm
    rd = (w >> 7) & 31
    if PC + disp != TARGET or rd != 1 or raw.hex() != 'efb0e060':
        raise ValueError('JAL bytes/target/rd mismatch')
    return {'entry': entry, 'pc': PC, 'bytes': raw.hex(), 'opcode': 0x6f,
            'rd': rd, 'displacement': disp, 'target': PC + disp,
            'walk_instruction_count': len(steps), 'walk_2byte': sum(n == 2 for _, n in steps),
            'walk_4byte': sum(n == 4 for _, n in steps)}


def run(path):
    try:
        data = path.read_bytes()
        if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError('pre-check full BIN size/hash mismatch')
        result = inspect(data)
        after = path.read_bytes()
        if len(after) != SIZE or hashlib.sha256(after).hexdigest() != SHA or after != data:
            raise ValueError('post-check full BIN size/hash mismatch')
        return {'passed': False, 'boundary_checks_passed': True, 'sha256': SHA,
                'candidate': result, 'scope': 'conditional function-entry plus linear decode; not proof of executable code or branch reachability'}
    except (OSError, ValueError) as exc:
        return {'passed': False, 'boundary_checks_passed': False, 'error': str(exc)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bin', type=Path, default=BIN)
    args = parser.parse_args()
    print(json.dumps(run(args.bin), indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
