#!/usr/bin/env python3
"""Bounded raw-pattern survey, not a function or instruction-boundary proof."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, END = 0x8000, 0x10000, 0x14000

def main():
    b = BIN.read_bytes()
    if len(b) != 76800 or hashlib.sha256(b).hexdigest() != SHA:
        raise ValueError('truth BIN length or full SHA-256 mismatch')
    if not (BASE <= START < END <= BASE + len(b)):
        raise ValueError('survey range outside BIN')
    candidates = []
    for pc in range(START, END - 5, 2):
        off = pc - BASE
        raw = b[off:off+6]
        w = int.from_bytes(raw[:4], 'little')
        if w & 127 != 3 or (w >> 15) & 31 != 3 or raw[4:] != b'\x82\x80':
            continue
        calls = []
        # Raw halfword-aligned opcode scan: not evidence of instruction boundaries.
        for pos in range(0, len(b)-3, 2):
            j = int.from_bytes(b[pos:pos+4], 'little')
            if j & 127 != 0x6f or (j >> 7) & 31 != 1:
                continue
            imm = ((j >> 31) << 20) | (((j >> 12) & 255) << 12) | (((j >> 20) & 1) << 11) | (((j >> 21) & 1023) << 1)
            if imm & (1 << 20):
                imm -= 1 << 21
            if BASE + pos + imm == pc:
                calls.append({'pc': hex(BASE+pos), 'bytes': b[pos:pos+4].hex(), 'opcode': '0x6f', 'rd': 1, 'target': hex(pc)})
        reason = {0x10402: 'existing v4160-10402-pure-c', 0x10408: 'existing v4160-10408-pure-c'}.get(pc, 'not selected: function boundaries, caller validity and pure-C coverage not established')
        imm = w >> 20
        if imm & 0x800:
            imm -= 0x1000
        candidates.append({'address': hex(pc), 'bytes': raw.hex(), 'rd': (w >> 7) & 31, 'funct3': (w >> 12) & 7, 'gp_offset': imm, 'raw_jal_hits': calls, 'reason': reason})
    print(json.dumps({'schema': 'bounded-gp-pattern-survey-v1', 'bin_sha256': SHA, 'base': hex(BASE), 'range_half_open': [hex(START), hex(END)], 'pattern': '32-bit load rs1=x3 followed by 0x8082 at 2-byte-aligned candidate start', 'candidates': candidates, 'passed': False, 'limitations': ['raw matches only; no decoded instruction boundaries or verified caller', 'no ABI, live gp, RAM, relocation, ELF mapping or full-image proof', 'does not cover other leaf shapes or addresses outside range']}, indent=2))
    return 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}), file=sys.stderr)
        sys.exit(1)
