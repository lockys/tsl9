#!/usr/bin/env python3
"""Bounded instruction-derived TX loop/tail model; no target execution or writes."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CAND = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin'
HASHES = ('602881604e3c6a4bcf2642fc4433f90451975aa5724262ad0e46a5c192331dbd',
          '719bf4f239f7ee5ef815e2d666de2a2439777ffb3936a2b105c4707a7351eda4')
MASK = 0xffffffff


def check_image(path, digest):
    if path.stat().st_size != 76800:
        raise ValueError('image size')
    with path.open('rb') as f:
        f.seek(0x8b0a - 0x8000)
        data = f.read(0x62)
    if len(data) != 0x62 or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('instruction window mismatch')


def run(version, state, memory, budget=1040, mutant=False):
    """Model normal entry 8b0a through indirect tail; missing bytes raise KeyError.

    memory is a byte-addressed mapping; read/write events preserve width and order.
    No alignment traps, interrupts, concurrent writers, or MMIO side effects modeled.
    """
    if version not in ('ref', 'candidate'):
        raise ValueError('version')
    r = dict(state)
    m = dict(memory)
    events = []
    def read(addr, width):
        addr &= MASK
        value = sum(m[(addr+i) & MASK] << (8*i) for i in range(width))
        events.append(('read', addr, width, value))
        return value
    def write(addr, width, value):
        addr &= MASK
        value &= (1 << (8*width))-1
        # Require pre-mapped bytes, including write-only destinations.
        if any(((addr+i) & MASK) not in m for i in range(width)):
            raise KeyError(addr)
        events.append(('write', addr, width, value))
        for i in range(width):
            m[(addr+i) & MASK] = (value >> (8*i)) & 255
    steps = 0
    while True:
        r['a0'] = r['a1'] & 0xffff
        # ref bltu -> body; candidate bgeu -> tail (complement).
        body = r['a0'] < r['s0'] if version == 'ref' else not (r['a0'] >= r['s0'])
        if not body:
            break
        if steps >= budget:
            raise RuntimeError('loop budget exhausted')
        steps += 1
        r['a0'] = read(r['s1'] + r['a1'], 1)
        r['a6'] = (r['a5'] + r['a1']) & MASK
        r['a1'] = (r['a1'] + 1) & MASK
        r['a4'] = (r['a4'] + r['a0']) & MASK
        write(r['a6'] + 5, 1, r['a0'])
        r['a4'] &= 255
    r['a5'] = (r['a5'] + r['s0']) & MASK
    write(r['a5'] + 5, 1, r['a4'] + (1 if mutant else 0))
    r['a5'] = (r['a2'] * 0x426) & MASK
    r['s0'] = (r['s0'] + 6) & MASK
    r['a2'] = (r['a2'] << 2) & MASK
    for reg, off in [('ra', 28), ('s1', 20), ('s2', 16), ('s3', 12)]:
        r[reg] = read(r['sp'] + off, 4)
    r['a1'] = 1
    r['a5'] = (r['a5'] + r['a3']) & MASK
    write(r['a5'] + 2, 2, r['s0'])
    write(r['a5'] + 4, 2, 0)
    if version == 'ref':
        r['a5'] = (r['gp'] + 0x94) & MASK
        r['a2'] = (r['a2'] + r['a5']) & MASK
    else:
        r['a2'] = (r['a2'] + r['gp']) & MASK
        r['a2'] = (r['a2'] + 0x94) & MASK
    r['s0'] = read(r['sp'] + 24, 4)
    r['a5'] = 0x40000
    r['t1'] = read(0x40050, 4)
    r['a0'] = read(r['a2'], 1)
    r['sp'] = (r['sp'] + 32) & MASK
    return r, m, events, steps


if __name__ == '__main__':
    check_image(REF, HASHES[0]); check_image(CAND, HASHES[1])
    print('Instruction windows verified; run: python -m unittest discover -s experiments/tsl9-tx-loop-behavior -p "test_*.py"')
