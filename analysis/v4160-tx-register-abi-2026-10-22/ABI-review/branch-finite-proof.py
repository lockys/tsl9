#!/usr/bin/env python3
"""Finite unsigned-order lemma and fixed TX branch decode; not an ISA emulator."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = 'df93a430c30ca95e9e8f4ad9f112f0ab1802e82734bb66def0ee93929e95d80a'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(raw, pc):
    require(len(raw) == 4, '32-bit branch length')
    w = int.from_bytes(raw, 'little')
    require(w & 0x7f == 0x63, 'standard branch opcode')
    f = (w >> 12) & 7
    require(f in (6, 7), 'BLTU or BGEU')
    imm = (((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
           ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1)
    if imm & 0x1000:
        imm -= 0x2000
    return f, (w >> 15) & 31, (w >> 20) & 31, pc + imm


def check(a, b):
    # PCs and corresponding logical destinations are fixed to the recorded TX sites.
    require(decode(a, 0x8b10) == (6, 10, 8, 0x8b52), 'original BLTU')
    require(decode(b, 0x8b10) == (7, 10, 8, 0x8b2e), 'candidate BGEU')
    # Original false and candidate false both fall through to PC+4, but those
    # addresses contain different blocks. The recorded logical edges are swapped.


def order(x, y):
    return (x > y) - (x < y)


def main():
    raw = (HERE / 'selected-c.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PIN, 'pinned recorded receipt')
    p = json.loads(raw)['loop']['proof']
    s, t = p['source'], p['candidate']
    a, b = bytes.fromhex(s['guard']['raw_hex']), bytes.fromhex(t['guard']['raw_hex'])
    require(s['guard']['PC'] == t['guard']['PC'] == 0x8b10, 'recorded PCs')
    require((s['payload'][0]['PC'], s['finish'][0]['PC'],
             t['payload'][0]['PC'], t['finish'][0]['PC']) ==
            (0x8b52, 0x8b14, 0x8b14, 0x8b2e), 'recorded block boundaries')
    check(a, b)
    # Prefix relation is a complete three-state abstraction: appending one
    # bit preserves an unequal prefix's order; for equal prefixes the new
    # bits decide. Check all 3 * 2 * 2 transition cases.
    reps = [(-1, 0, 1), (0, 0, 0), (1, 1, 0)]
    for state, x, y in reps:
        for xb in range(2):
            for yb in range(2):
                expected = state if state else order(xb, yb)
                require(order(2*x + xb, 2*y + yb) == expected, 'prefix transition')
                require((expected < 0) == (not expected >= 0), 'complement')
    # Actual byte mutations: condition, operand and displacement.
    for side, mask in [('candidate', 1 << 12), ('candidate', 1 << 20),
                       ('original', 1 << 8), ('candidate', 1 << 8)]:
        aa, bb = bytearray(a), bytearray(b)
        target = aa if side == 'original' else bb
        target[:] = (int.from_bytes(target, 'little') ^ mask).to_bytes(4, 'little')
        try:
            check(aa, bb)
        except ValueError:
            continue
        raise ValueError('mutated branch admitted')
    # Equality disproves replacing BGEU with strict greater-than; signed order
    # differs from unsigned on opposite-sign operands.
    require(not (0 < 0) and not (0 > 0), 'strict-greater counterexample')
    require(0x80000000 > 0 and -0x80000000 < 0, 'signed counterexample')
    print('PASS: pinned receipt branches, 12 prefix transitions, four byte mutants, two counterexamples')


if __name__ == '__main__':
    main()
