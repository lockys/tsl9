#!/usr/bin/env python3
"""Bounded, static raw-field evidence; never execute the target."""
import sys
if not sys.flags.isolated or not sys.dont_write_bytecode:
    sys.exit('Run with Python -I -B or -I -OB')

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'experiments/v4160-six-leaf-aggregate/run-01/reference.bin'
SOURCE = ROOT / 'experiments/tsl9-v4160-startup/src/conditional_runtime_native.c'
BASE = 0x8000
EXPECTED = {'bin': (76800, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
            'source': (249774, '0071b501bd5129ff1840e644d06070ca1eeb548ffcba998c37254c9fd196fda4')}
SITES = [(0x12036, 'u', (23, 24, 0x8000)),
         (0x1203a, 'i', (19, 24, 0, 24, 1538)),
         (0x12040, 'u', (55, 26, 0x40000)),
         (0x12056, 'i', (3, 15, 2, 26, 60)),
         (0x1205e, 'cr', (2, 4, 1, 15, 0))]

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(kind, raw):
    if len(raw) != (2 if kind == 'cr' else 4):
        raise ValueError('short instruction')
    n = int.from_bytes(raw, 'little')
    if kind == 'u':
        return n & 127, (n >> 7) & 31, signed(n & 0xfffff000, 32)
    if kind == 'i':
        return n & 127, (n >> 7) & 31, (n >> 12) & 7, (n >> 15) & 31, signed(n >> 20, 12)
    if kind == 'cr':
        return n & 3, (n >> 13) & 7, (n >> 12) & 1, (n >> 7) & 31, (n >> 2) & 31
    raise ValueError('unknown kind')

def snapshot():
    b, s = BIN.read_bytes(), SOURCE.read_bytes()
    meta = {name: {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
            for name, data in [('bin', b), ('source', s)]}
    meta['caller_bytes_12036_12062'] = b[0x12036-BASE:0x12062-BASE].hex()
    return meta, b

def scan_adjacent_lui_store(b):
    # Search every halfword as a possible instruction start, not a CFG/disassembly.
    # Only immediately adjacent 32-bit LUI + SW, same nonzero base, exact 0x4003c.
    hits = []
    for off in range(0, len(b)-7, 2):
        u = int.from_bytes(b[off:off+4], 'little')
        w = int.from_bytes(b[off+4:off+8], 'little')
        rd = (u >> 7) & 31
        imm = signed(((w >> 25) << 5) | ((w >> 7) & 31), 12)
        if (u & 127 == 55 and rd and w & 127 == 35 and (w >> 12) & 7 == 2
                and (w >> 15) & 31 == rd and (signed(u & 0xfffff000, 32) + imm) & 0xffffffff == 0x4003c):
            hits.append({'pc': hex(BASE+off), 'raw': b[off:off+8].hex(), 'source_register': (w >> 20) & 31})
    return hits

def analyze(b):
    fields, mutations = [], []
    for pc, kind, expected in SITES:
        off = pc-BASE
        raw = b[off:off+(2 if kind == 'cr' else 4)]
        actual = decode(kind, raw)
        if actual != expected:
            raise ValueError('field mismatch at '+hex(pc))
        mutated = bytearray(raw)
        mutated[0] ^= 4 if kind == 'cr' else 0x80
        if decode(kind, mutated) == expected:
            raise ValueError('mutation survived at '+hex(pc))
        fields.append({'pc': hex(pc), 'raw': raw.hex(), 'kind': kind, 'fields': actual})
        mutations.append({'pc': hex(pc), 'raw': mutated.hex(), 'fields': decode(kind, mutated)})
    return {'fields': fields, 'direct_mutations': mutations,
            'table_base': hex(0x12036 + 0x8000 + 1538),
            'slot': hex(0x40000 + 60), 'jalr_return_pc': hex(0x1205e + 2),
            'adjacent_lui_sw_hits': scan_adjacent_lui_store(b)}

def main():
    result = {'passed': False, 'global_passed': False, 'local_checks_passed': False}
    before = None
    try:
        before, b = snapshot()
        result['pre'] = before
        for name, (size, digest) in EXPECTED.items():
            if before[name] != {'size': size, 'sha256': digest}:
                raise ValueError(name + ' snapshot mismatch')
        result['analysis'] = analyze(b)
        result['local_checks_passed'] = True
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        try:
            after, _ = snapshot()
            result['post'] = after
            if before is None or before != after:
                raise ValueError('pre/post snapshots differ or pre unavailable')
        except Exception as exc:
            result['local_checks_passed'] = False
            result['post_error'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
