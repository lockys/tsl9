#!/usr/bin/env python3
"""Offline raw RV32 JAL/C.J/C.JAL pattern scan, not a disassembler."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, END = 0x8000, 0x1ac00
TARGET_START, TARGET_END = 0x14056, 0x14c8a


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(raw, pc):
    if len(raw) < 2:
        return None
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 == 1 and h >> 13 in (1, 5):
        imm = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 |
               ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 |
               ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 |
               ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
        kind = 'C.JAL' if h >> 13 == 1 else 'C.J'
        rd, size, displacement = (1 if kind == 'C.JAL' else 0), 2, signed(imm, 12)
    elif len(raw) >= 4 and h & 0x7f == 0x6f:
        w = int.from_bytes(raw[:4], 'little')
        imm = (((w >> 31) & 1) << 20 | ((w >> 21) & 0x3ff) << 1 |
               ((w >> 20) & 1) << 11 | ((w >> 12) & 0xff) << 12)
        kind, rd, size, displacement = 'JAL', (w >> 7) & 31, 4, signed(imm, 21)
    else:
        return None
    return {'src': pc, 'target': (pc + displacement) & 0xffffffff,
            'kind': kind, 'rd': rd, 'displacement': displacement,
            'bytes': raw[:size].hex()}


def scan(data):
    candidates = []
    for pc in range(BASE, END, 2):
        offset = pc - BASE
        # A 32-bit window must fit wholly within the scan range.
        item = decode(data[offset:min(offset + 4, END - BASE)], pc)
        if item is not None and TARGET_START <= item['target'] < TARGET_END:
            candidates.append(item)
    return candidates


def run(path):
    try:
        data = path.read_bytes()
    except OSError as exc:
        return {'passed': False, 'bounded_scan_checks_passed': False, 'error': str(exc)}
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != 76800 or digest != SHA256:
        return {'passed': False, 'bounded_scan_checks_passed': False,
                'error': 'full BIN size or SHA-256 mismatch: size=%d sha256=%s' % (len(data), digest)}
    candidates = scan(data)
    # Prior local disassembly: experiments/tsl9-ota-dispatch-14056/README.md.
    known = {'src': 0x8a48, 'target': 0x14056, 'kind': 'JAL', 'rd': 1,
             'displacement': 0xb60e, 'bytes': 'efb0e060'}
    if known not in candidates:
        raise ValueError('known pinned 0x8a48 caller mismatch')
    outside = [dict(item, instruction_boundary=(
        'confirmed conditional on documented 0x888c entry and linear walk'
        if item == known else 'unresolved')) for item in candidates
        if not TARGET_START <= item['src'] < TARGET_END]
    counts = Counter(item['kind'] for item in outside)
    try:
        post_data = path.read_bytes()
    except OSError as exc:
        return {'passed': False, 'bounded_scan_checks_passed': False,
                'error': 'post-scan full BIN read failed: %s' % exc}
    if post_data != data or hashlib.sha256(post_data).hexdigest() != SHA256:
        return {'passed': False, 'bounded_scan_checks_passed': False,
                'error': 'post-scan full BIN bytes or SHA-256 mismatch'}
    return {'passed': False, 'bounded_scan_checks_passed': True, 'sha256': digest,
            'post_sha256': hashlib.sha256(post_data).hexdigest(), 'size': len(data),
            'mapping_base': BASE, 'scan_range': [BASE, END],
            'target_range': [TARGET_START, TARGET_END],
            'halfword_starts': (END - BASE) // 2,
            'counts': {k: counts[k] for k in ('JAL', 'C.J', 'C.JAL')},
            'total': len(outside), 'known_caller_checked': known,
            'limitations': 'Raw overlapping patterns only; except the documented conditional 0x8a48 boundary, boundaries are unresolved. No code/data or reachability conclusion; excludes other control flow and is not a complete CFG.',
            'candidates': outside}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bin', type=Path, default=BIN)
    args = parser.parse_args()
    try:
        result = run(args.bin)
    except (OSError, ValueError) as exc:
        print(json.dumps({'passed': False, 'bounded_scan_checks_passed': False, 'error': str(exc)}))
        return 1
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
