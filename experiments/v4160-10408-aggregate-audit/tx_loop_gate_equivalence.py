#!/usr/bin/env python3
"""Compare only the TX copy-loop gate using fixed original/candidate bytes.

The original jumps to the copy body on unsigned a0<s0; the candidate jumps to
its exit when unsigned a0>=s0. The two bodies and exits are NOT compared here.
"""
import argparse
import importlib.util
import json
from pathlib import Path

here = Path(__file__).resolve().parent

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

m = load('tx_map', here / 'tx_instruction_map.py')
g = load('guard', here / 'tx_guard_branch_equivalence.py')


def gate(item, a0, s0):
    funct3, rs1, rs2, _ = item
    m.need((rs1, rs2) == (10, 8), 'unexpected source registers')
    a0, s0 = a0 & 0xffffffff, s0 & 0xffffffff
    if funct3 == 6:
        return a0 < s0
    if funct3 == 7:
        return a0 >= s0
    raise ValueError('unexpected unsigned branch condition')


def check(original, candidate):
    for blob in (original, candidate):
        m.need(blob[0x8b0a-m.START:0x8b10-m.START] == bytes.fromhex('139505014181'), 'index narrowing bytes')
    x, y = g.branch(original, 0x8b10), g.branch(candidate, 0x8b10)
    m.need(x == (6, 10, 8, 0x8b52), 'original gate')
    m.need(y == (7, 10, 8, 0x8b2e), 'candidate gate')
    thresholds = (0, 1, 2, 1038, 1039, 1040, 32767, 65534, 65535, 65536, 0x10001, 0xffffffff)
    for index in range(65536):
        for s0 in thresholds:
            m.need(gate(x, index, s0) != gate(y, index, s0), 'copy/exit predicates disagree')
    # Replacing BGEU with BLTU makes the same condition select opposite roles.
    mutant = (6, 10, 8, 0x8b2e)
    m.need(gate(x, 0, 1) == gate(mutant, 0, 1), 'branch mutant survived')
    print(f'PASS: {65536 * len(thresholds)} index/length pairs; BLTU copy and BGEU exit are complements')
    print('LIMIT: assumes equal pre-gate registers; no copy-body, alias, ROM, or runtime equivalence')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', required=True, type=Path)
    a = p.parse_args()
    raw = a.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
    orig, cand, _ = m.construct(m.BIN.read_bytes(), receipt)
    check(orig, cand)


if __name__ == '__main__':
    main()
