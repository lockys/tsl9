#!/usr/bin/env python3
"""Offline syntactic constant propagation; not target execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, SLOT, MAX_INSNS = 0x8000, 0x4004c, 8
MASK = 0xffffffff


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def scan(data, base=BASE):
    counts = {k: {'starts': 0, 'sw_endpoints': 0, 'hits': 0} for k in ('LUI', 'AUIPC')}
    hits = []
    for off in range(0, len(data) - 3, 2):
        w = int.from_bytes(data[off:off+4], 'little')
        op, rd = w & 127, (w >> 7) & 31
        if op not in (0x37, 0x17) or rd == 0:
            continue
        kind = 'LUI' if op == 0x37 else 'AUIPC'
        counts[kind]['starts'] += 1
        regs = {0: 0, rd: ((w & 0xfffff000) + (base + off if op == 0x17 else 0)) & MASK}
        pos = off + 4
        for step in range(1, MAX_INSNS):
            if pos + 4 > len(data):
                break
            v = int.from_bytes(data[pos:pos+4], 'little')
            opcode, dest, f3, rs1 = v & 127, (v >> 7) & 31, (v >> 12) & 7, (v >> 15) & 31
            if opcode == 0x23 and f3 == 2:  # SW; terminal, never cross a store
                counts[kind]['sw_endpoints'] += 1
                imm = signed(((v >> 25) << 5) | ((v >> 7) & 31), 12)
                if rs1 in regs and (regs[rs1] + imm) & MASK == SLOT:
                    counts[kind]['hits'] += 1
                    hits.append({'pattern': kind, 'start': hex(base+off), 'sw': hex(base+pos),
                                 'instructions': step+1, 'base_register': rs1,
                                 'raw': data[off:pos+4].hex()})
                break
            if opcode != 0x13 or f3 != 0:  # any unknown, compressed, or control flow is a barrier
                break
            imm = signed(v >> 20, 12)
            value = (regs[rs1] + imm) & MASK if rs1 in regs else None
            if dest:
                if value is None:
                    regs.pop(dest, None)
                else:
                    regs[dest] = value
            pos += 4
    return {'halfword_start_positions': max(0, (len(data)-2)//2), 'max_instructions': MAX_INSNS,
            'patterns': counts, 'candidates': hits}


def survey(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('reference size or SHA-256 mismatch')
    return {'sha256': SHA, 'base': hex(BASE), 'end_exclusive': hex(BASE+len(data)),
            'slot': hex(SLOT), 'search': scan(data), 'overall': False}


def main():
    try:
        print(json.dumps(survey(BIN.read_bytes()), indent=2))
    except (OSError, ValueError) as exc:
        print(json.dumps({'overall': False, 'error': str(exc)}))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
