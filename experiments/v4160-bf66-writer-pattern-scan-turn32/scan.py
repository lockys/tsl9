#!/usr/bin/env python3
"""Bounded raw RV32 encoding arithmetic, not target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
                '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')}
BASE = 0x8000
TARGET = 0x2000bf66
MASK = 0xffffffff


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def scan(data, base=BASE, target=TARGET):
    """Index every complete 12-byte window starting on a 16-bit boundary."""
    hits = []
    counts = {'aligned_16_only': 0, 'aligned_32': 0}
    for off in range((-base) & 1, len(data) - 11, 2):
        pc = (base + off) & MASK
        alignment = 'aligned_32' if pc % 4 == 0 else 'aligned_16_only'
        counts[alignment] += 1
        a = int.from_bytes(data[off:off+4], 'little')
        if a & 0x7f not in (0x17, 0x37):
            continue
        b = int.from_bytes(data[off+4:off+8], 'little')
        c = int.from_bytes(data[off+8:off+12], 'little')
        rd = (a >> 7) & 31
        if (not rd or b & 0x7f != 0x13 or (b >> 12) & 7 or
                (b >> 7) & 31 != rd or (b >> 15) & 31 != rd or
                c & 0x7f != 0x23 or (c >> 12) & 7 != 1 or
                (c >> 15) & 31 != rd):
            continue
        upper = signed(a & 0xfffff000, 32)
        add = signed(b >> 20, 12)
        store = signed(((c >> 25) << 5) | ((c >> 7) & 31), 12)
        value = ((pc if a & 0x7f == 0x17 else 0) + upper + add) & MASK
        address = (value + store) & MASK
        if address == target:
            hits.append({'offset': off, 'pc': pc, 'alignment': alignment,
                         'bytes': data[off:off+12].hex(),
                         'upper_opcode': 'AUIPC' if a & 0x7f == 0x17 else 'LUI',
                         'register': rd, 'store_value_register': (c >> 20) & 31,
                         'upper_signed': upper, 'addi_signed': add,
                         'sh_signed': store, 'address': address})
    return {'windows': counts, 'hits': hits, 'hit_count': len(hits)}


def snapshot():
    data, status = {}, {}
    for name, (path, digest) in PINS.items():
        try:
            blob = (ROOT / path).read_bytes()
            data[name] = blob
            status[name] = {'size': len(blob), 'sha256': hashlib.sha256(blob).hexdigest()}
            status[name]['ok'] = status[name]['sha256'] == digest
        except OSError as exc:
            status[name] = {'ok': False, 'error': str(exc)}
    return data, status


def run():
    result = {'passed': False, 'bounded': False,
              'scope': 'Raw adjacent encodings only, not proof of code, CFG, execution, memory or writer completeness; other writers remain unknown.'}
    before, pre = snapshot()
    analysis = None
    if all(v['ok'] for v in pre.values()) and len(before['bin']) == 76800:
        analysis = scan(before['bin'])
    after, post = snapshot()
    drift = [name for name in PINS if before.get(name) != after.get(name)]
    result['inputs'] = {'pre': pre, 'post': post, 'drift': drift}
    if analysis is not None and all(v['ok'] for v in post.values()) and not drift:
        result['bounded'] = True
        result['scan'] = analysis
    else:
        result['error'] = 'input pin, length, or snapshot mismatch'
    return result


def main():
    print(json.dumps(run(), sort_keys=True))
    return 1  # Global proof is deliberately not claimed.


if __name__ == '__main__':
    sys.exit(main())
