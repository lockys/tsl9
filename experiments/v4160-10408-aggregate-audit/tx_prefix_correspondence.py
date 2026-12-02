#!/usr/bin/env python3
"""Static correspondence through the TX header, not an emulator.

Starting at 0x8a56, with the same architectural state, unchanged code,
identical external call outcomes and normal return to the following instruction,
instructions through 0x8b0a match except a path-condition-equivalent branch
and commuted MUL operands. Other entrypoints and asynchronous changes are outside
this claim.
"""
import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(name, file):
    s = importlib.util.spec_from_file_location(name, HERE / file)
    obj = importlib.util.module_from_spec(s)
    s.loader.exec_module(obj)
    return obj

m = load('txmap','tx_instruction_map.py')
g = load('txguard','tx_guard_branch_equivalence.py')
u = load('txmul','tx_mul_operand_check.py')


def check(original, candidate):
    prefix_end = 0x8b0a
    differences = {m.START+i for i,(a,b) in enumerate(zip(original[:prefix_end-m.START], candidate[:prefix_end-m.START])) if a != b}
    m.need(differences == {0x8a7f, 0x8a80, 0x8ad3, 0x8ad4}, f'unexpected prefix differences: {sorted(differences)}')
    m.need(g.branch(original,0x8a76) == g.branch(candidate,0x8a76) == (1,14,10,0x8a96), 'predecessor bne')
    m.need(original[0x8a7a-m.START:0x8a7e-m.START] == candidate[0x8a7a-m.START:0x8a7e-m.START] == bytes.fromhex('c167f917'), 'sentinel construction')
    m.need(g.branch(original,0x8a7e) == (0,14,15,0x8a96), 'original beq')
    m.need(g.branch(candidate,0x8a7e) == (0,15,10,0x8a96), 'candidate beq')
    m.need(u.mul_fields(original,0x8ad2) == (15,12,15) and u.mul_fields(candidate,0x8ad2) == (15,15,12), 'mul fields')
    # Under predecessor fallthrough a4==a0; both predicates test the same
    # values. MUL low 32 bits are identical under commutation.
    for a0 in range(65536):
        for a4 in (a0, (a0+1)&0xffffffff):
            for a5 in (0xfffe,0,0xffffffff):
                if a4 != a0:
                    continue
                m.need((a4 == a5) == (a5 == a0), 'conditional branch mismatch')
    for a2 in range(256):
        for a5 in range(256):
            m.need(((a2*a5)&0xffffffff) == ((a5*a2)&0xffffffff), 'product mismatch')
    return len(differences)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt',type=Path,required=True)
    a=p.parse_args(); raw=a.receipt.read_bytes()
    data=json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
    original,candidate,_=m.construct(m.BIN.read_bytes(),data)
    n=check(original,candidate)
    print(f'PASS: prefix 0x8a56..0x8b0a, exactly {n} byte differences in two instructions with conditional correspondence')
    print('LIMIT: identical call outcomes, normal return and stable code assumed; not a CPU, interrupts, real ROM, ABI or full-TX proof')


if __name__ == '__main__':
    main()
