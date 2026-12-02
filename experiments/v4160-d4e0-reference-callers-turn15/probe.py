#!/usr/bin/env python3
"""Pinned offline RV32 bit-pattern scan; no target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCES = {
    'src/native/receive/state_leaf_reads.c': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
    'src/native/receive/state_events.c': 'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf',
    'src/native/receive/ota_dispatch_146e8.inc': '81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3',
}
BASE, SIZE, LEAF, TARGET = 0x8000, 76800, 0xd4e0, 0x2000bf64
WINDOWS = {LEAF: '17f5ff1f034545a88280', 0xd4a8: '97f6ff1f83c6c6ab',
           0xd4c0: '97f6ff1f2382f6aa', 0x13870: 'ef901fc7', 0x146fc: 'ef805fde',
           0x1386c: '2307a100ef901fc71375f50793178501',
           0x146e8: '0d899317c5011645370700d07d17798d5d8daac2ef805fde1375f5079317750026457177'}
ENTRIES = ((0x1386c, 0x13870), (0x146e8, 0x146fc))

def require(ok, message):
    if not ok:
        raise ValueError(message)

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def read(data, pc, n, base=BASE):
    offset = pc - base
    require(n >= 0 and 0 <= offset and offset + n <= len(data), 'mapping: truncated or outside image')
    return data[offset:offset+n]

def pair(data, pc, base=BASE):
    raw = read(data, pc, 8, base)
    u, w = (int.from_bytes(raw[i:i+4], 'little') for i in (0, 4))
    upper, reg, op, funct = u & 127, (u >> 7) & 31, w & 127, (w >> 12) & 7
    require(upper in (0x17, 0x37), 'pair: upper opcode')
    require(reg != 0 and reg == (w >> 15) & 31, 'pair: base register')
    require((op, funct) in ((3, 4), (35, 0)), 'pair: consumer opcode/funct')
    imm = ((w >> 25) << 5 | (w >> 7) & 31) if op == 35 else w >> 20
    upper_imm, imm = signed(u & 0xfffff000, 32), signed(imm, 12)
    return {'pc': pc, 'upper': 'auipc' if upper == 0x17 else 'lui',
            'operation': 'lbu' if op == 3 else 'sb', 'base_register': reg,
            'data_register': ((w >> 7) & 31) if op == 3 else ((w >> 20) & 31),
            'upper_immediate': upper_imm, 'offset': imm,
            'target': ((pc if upper == 0x17 else 0) + upper_imm + imm) & 0xffffffff,
            'bytes': raw.hex()}

def jal(data, pc, base=BASE):
    raw = read(data, pc, 4, base)
    w = int.from_bytes(raw, 'little')
    require(w & 127 == 0x6f, 'jal: opcode')
    imm = (w >> 31 << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
    delta = signed(imm, 21)
    return {'pc': pc, 'rd': (w >> 7) & 31, 'offset': delta,
            'target': (pc + delta) & 0xffffffff, 'bytes': raw.hex()}

def boundaries(data, entry, end, base=BASE):
    require(entry % 2 == 0 and end >= entry and end % 2 == 0, 'boundary: alignment or range')
    pc, positions = entry, []
    while pc < end:
        half = int.from_bytes(read(data, pc, 2, base), 'little')
        length = 2 if half & 3 != 3 else 4
        require(length == 2 or half & 0x1f != 0x1f, 'boundary: unsupported long instruction')
        read(data, pc, length, base)
        positions.append([pc, length])
        pc += length
    require(pc == end, 'boundary: end inside instruction')
    return positions

def analyze(data):
    for pc, expected in WINDOWS.items():
        require(read(data, pc, len(bytes.fromhex(expected))).hex() == expected, 'window: %#x' % pc)
    leaf = pair(data, LEAF)
    require(leaf['target'] == TARGET and leaf['base_register'] == 10 and leaf['data_register'] == 10 and leaf['operation'] == 'lbu', 'leaf decode')
    pairs, calls = [], []
    for off in range(0, len(data)-7, 2):
        try:
            item = pair(data, BASE + off)
            if item['target'] == TARGET: pairs.append(item)
        except ValueError:
            pass
    for off in range(0, len(data)-3, 2):
        try:
            item = jal(data, BASE + off)
            if item['target'] == LEAF: calls.append(item)
        except ValueError:
            pass
    require([(x['pc'], x['rd']) for x in calls] == [(0x13870, 1), (0x146fc, 1)], 'scan: jal candidates')
    require([(x['pc'], x['upper'], x['operation']) for x in pairs] ==
            [(0xd4a8, 'auipc', 'lbu'), (0xd4c0, 'auipc', 'sb'), (LEAF, 'auipc', 'lbu')], 'scan: pair candidates')
    walks = [{'entry': entry, 'call': end, 'lengths': boundaries(data, entry, end)} for entry, end in ENTRIES]
    require([x['offset'] for x in calls] == [-25488, -29212], 'scan: exact displacements')
    return {'leaf': leaf, 'raw_candidate_pairs': pairs, 'raw_candidate_jal': calls,
            'conditional_boundary_walks': walks, 'confirmed_code': [], 'confirmed_code_note': 'Raw image patterns alone do not establish instruction boundaries or execution.'}

def main():
    data = BIN.read_bytes()
    require(len(data) == SIZE and hashlib.sha256(data).hexdigest() == SHA, 'identity: BIN')
    for name, digest in SOURCES.items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, 'identity: ' + name)
    result = analyze(data)
    print(json.dumps({'passed': False, 'bounded_scan_checks_passed': True,
                      'mapping': [BASE, BASE + SIZE], 'scan': result,
                      'limitation': 'Static bounded patterns only; no runtime, initialization, caller identity or global completeness proof.'}, indent=2))

def cli():
    try:
        main()
    except (ValueError, OSError) as exc:
        print(json.dumps({'passed': False, 'bounded_scan_checks_passed': False, 'error': str(exc)}, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(cli())
