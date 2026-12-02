#!/usr/bin/env python3
"""Bounded, offline RV32 raw-bit provenance checks; no target execution."""
import hashlib
import json
import sys
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
LEAF = 0x105c4

# Instruction boundaries and exact bytes for the bounded dataflow evidence.
SITES = {
    0x105c4: '034535007115133515008280',
    0x10944: '411122c4aa852a84',
    0x1094c: '17050000130585c7',
    0x10954: '06c6', 0x10956: 'eff07fee',
    0x1083c: '4111aa872e8522c406c68297',
    0x10bc2: '411122c4', 0x10bc6: '970600009386869a',
    0x10bce: '2a840946a9451385611406c6',
    0x10bda: 'eff0dfbe', 0x10bde: '22872244b240',
    0x10be4: '970600009386069e',
    0x10bec: '0d46a945138571144101e1b7',
    0x10bbe: '6ff09fc0',
    0x107c6: '011122cc2a843a8526ca06ce2ec6b2848296',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def signed(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def at(data, pc, count):
    off = pc - BASE
    need(off >= 0 and off + count <= len(data), 'address out of range')
    return data[off:off + count]


def pair(data, pc):
    raw = at(data, pc, 8)
    u = int.from_bytes(raw[:4], 'little')
    i = int.from_bytes(raw[4:], 'little')
    rd = (u >> 7) & 31
    need(u & 127 == 0x17 and i & 0x707f == 0x13, 'pair opcode')
    need(rd != 0 and rd == (i >> 7) & 31 and rd == (i >> 15) & 31, 'pair registers')
    hi = signed(u & 0xfffff000, 32)
    lo = signed(i >> 20, 12)
    return rd, (pc + hi + lo) & 0xffffffff


def jal(data, pc):
    w = int.from_bytes(at(data, pc, 4), 'little')
    need(w & 127 == 0x6f, 'jal opcode')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    return (w >> 7) & 31, (pc + signed(imm, 21)) & 0xffffffff


def cj(data, pc):
    h = int.from_bytes(at(data, pc, 2), 'little')
    need(h & 0xe003 == 0xa001, 'c.j opcode')
    imm = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 |
           ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 |
           ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 |
           ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
    return pc + signed(imm, 12)


def cmv(data, pc, rd, rs):
    h = int.from_bytes(at(data, pc, 2), 'little')
    need(h & 0xf003 == 0x8002 and (h >> 7) & 31 == rd and (h >> 2) & 31 == rs and rd and rs, 'c.mv fields')


def cjalr(data, pc, rs, value):
    h = int.from_bytes(at(data, pc, 2), 'little')
    need(h & 0xf07f == 0x9002 and (h >> 7) & 31 == rs and rs, 'c.jalr fields')
    return ((value + 0) & 0xffffffff & ~1, (pc + 2) & 0xffffffff)


def evidence(data):
    for pc, expected in SITES.items():
        need(at(data, pc, len(bytes.fromhex(expected))).hex() == expected, 'bytes at %#x' % pc)
    for pc, reg, target in ((0x1094c, 10, LEAF), (0x10bc6, 13, 0x1056e), (0x10be4, 13, LEAF)):
        need(pair(data, pc) == (reg, target), 'pair target at %#x' % pc)
    for pc, rd, target in ((0x10956, 1, 0x1083c), (0x10bda, 1, 0x107c6), (0x10bbe, 0, 0x107c6)):
        need(jal(data, pc) == (rd, target), 'jal target at %#x' % pc)
    need(cj(data, 0x10bf6) == 0x10bbe, 'c.j target at 0x10bf6')
    for pc, rd, rs in ((0x10948, 11, 10), (0x1083e, 15, 10), (0x10840, 10, 11),
                       (0x10bce, 8, 10), (0x10bde, 14, 8), (0x107ca, 8, 10),
                       (0x107cc, 10, 14)):
        cmv(data, pc, rd, rs)
    need(cjalr(data, 0x10846, 15, LEAF) == (LEAF, 0x10848), 'c.jalr target at 0x10846')
    need(cjalr(data, 0x107d6, 13, LEAF) == (LEAF, 0x107d8), 'c.jalr target at 0x107d6')
    return True


def scan(data):
    pairs, jals, literals = [], [], []
    for off in range(0, len(data) - 7, 2):
        pc = BASE + off
        try:
            rd, target = pair(data, pc)
            if target == LEAF: pairs.append([pc, rd])
        except ValueError:
            pass
    for off in range(0, len(data) - 3, 2):
        pc = BASE + off
        try:
            rd, target = jal(data, pc)
            if target == LEAF: jals.append([pc, rd])
        except ValueError:
            pass
    for off in range(len(data) - 3):
        if int.from_bytes(data[off:off+4], 'little') == LEAF:
            literals.append(BASE + off)
    need(pairs == [[0x1094c, 10], [0x10be4, 13]], 'bounded pair scan')
    need(not jals and not literals, 'bounded direct/literal scan')
    return {'auipc_addi': pairs, 'jal': jals, 'literal32': literals}


def main():
    data = BIN.read_bytes()
    need(len(data) == 76800 and hashlib.sha256(data).hexdigest() == SHA, 'BIN identity')
    evidence(data)
    print(json.dumps({'passed': True, 'sha256': SHA, 'range': [BASE, BASE + len(data)], 'scan': scan(data), 'optimize': sys.flags.optimize}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as exc:
        print('FAIL:', exc, file=sys.stderr)
        sys.exit(1)
