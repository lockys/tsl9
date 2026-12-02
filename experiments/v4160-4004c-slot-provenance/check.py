#!/usr/bin/env python3
"""Pinned offline byte-pattern evidence only; never executes target instructions."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, END, SLOT = 0x8000, 0x1ac00, 0x4004c
WINDOW = bytes.fromhex('b707040003a3c704b147b385f50297470020938727f032873146ae9701c5be853a850283ba853e85edbf')


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def guard(data):
    if len(data) != END - BASE or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('reference size or SHA-256 mismatch')
    window(data, 0x82a8, WINDOW)
    return data


def window(data, address, expected):
    off = address - BASE
    if off < 0 or off + len(expected) > len(data) or data[off:off + len(expected)] != expected:
        raise ValueError('position-specific window mismatch')


def direct_candidates(data):
    # Every halfword, not an instruction-boundary or reachability claim.
    out = []
    for off in range(0, len(data) - 1, 2):
        h = int.from_bytes(data[off:off+2], 'little')
        pc = BASE + off
        if h & 3 == 1 and h >> 13 in (1, 5):
            imm = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 | (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 | (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
            imm -= 4096 if imm & 2048 else 0
            if pc + imm == 0x82a8:
                out.append({'pc': hex(pc), 'kind': 'c.jal' if h >> 13 == 1 else 'c.j', 'bytes': data[off:off+2].hex()})
        if h & 3 == 3 and off + 4 <= len(data):
            w = int.from_bytes(data[off:off+4], 'little')
            if w & 127 == 0x6f:
                imm = ((w >> 31 & 1) << 20 | (w >> 21 & 1023) << 1 | (w >> 20 & 1) << 11 | (w >> 12 & 255) << 12)
                imm -= 1 << 21 if imm & (1 << 20) else 0
                if pc + imm == 0x82a8:
                    out.append({'pc': hex(pc), 'kind': 'jal', 'rd': (w >> 7) & 31, 'bytes': data[off:off+4].hex()})
    return out


def survey(data):
    guard(data)
    raw = module('slot_raw', 'experiments/tsl9-slot-4004c-raw-scan/scan.py')
    stores = module('slot_gap', 'experiments/tsl9-slot-4004c-bounded-gap/scan.py')
    needle = SLOT.to_bytes(4, 'little')
    return {'reference_sha256': SHA, 'base': hex(BASE), 'end_exclusive': hex(END),
            'slot': hex(SLOT), 'slot_in_image': BASE <= SLOT and SLOT + 4 <= END,
            'window_82a8': WINDOW.hex(), 'direct_jal_candidates_to_82a8': direct_candidates(data),
            'slot_literal_byte_offsets_va': [hex(BASE+i) for i in range(len(data)-3) if data[i:i+4] == needle],
            'bounded_lui_load_candidates': raw.scan(data, BASE),
            'bounded_lui_store_candidates': stores.scan(data, BASE),
            'target_slot_value_present': False, 'target_resolved': False, 'overall': False}


def main():
    try:
        print(json.dumps(survey(BIN.read_bytes()), indent=2))
    except (ValueError, OSError) as e:
        print(json.dumps({'overall': False, 'error': str(e)}))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
