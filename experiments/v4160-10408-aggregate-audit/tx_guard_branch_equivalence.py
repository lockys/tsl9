#!/usr/bin/env python3
"""Instruction-field and path-condition proof for TX guard at 0x8a76..0x8a7e.

Local diagnostic receipt supplies candidate TX bytes. This models only the
branch instructions, given successful prior execution and unmodified registers.
It is not an emulator, full function equivalence, or runtime/ROM evidence.
"""
import argparse
import importlib.util
import json
from pathlib import Path

path = Path(__file__).with_name('tx_instruction_map.py')
spec = importlib.util.spec_from_file_location('tx_map', path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def branch(code, pc):
    word = int.from_bytes(code[pc-m.START:pc-m.START+4], 'little')
    opcode = word & 127
    m.need(opcode == 0x63, 'not a branch')
    funct3 = (word >> 12) & 7
    rs1, rs2 = (word >> 15) & 31, (word >> 20) & 31
    imm = ((word >> 31) << 12) | (((word >> 7) & 1) << 11) | (((word >> 25) & 63) << 5) | (((word >> 8) & 15) << 1)
    if imm & 0x1000:
        imm -= 0x2000
    return funct3, rs1, rs2, (pc + imm) & 0xffffffff


def decision(pre, later, a4, a0, a5):
    regs = {10: a0 & 0xffffffff, 14: a4 & 0xffffffff, 15: a5 & 0xffffffff}
    def taken(item):
        funct3, a, b, _ = item
        if funct3 == 0:
            return regs[a] == regs[b]
        if funct3 == 1:
            return regs[a] != regs[b]
        raise ValueError('unsupported condition')
    if taken(pre):
        return 'prior_branch'
    return 'later_branch' if taken(later) else 'fallthrough'


def inspect(original, candidate):
    # At the later branch, the same LUI/ADDI sets a5=0xfffe. Verify the bytes,
    # as well as the branch operands/targets, rather than trusting disassembly text.
    m.need(original[0x8a7a-m.START:0x8a7e-m.START] == bytes.fromhex('c167f917') ==
           candidate[0x8a7a-m.START:0x8a7e-m.START], 'constant setup')
    pre_o, pre_c = branch(original, 0x8a76), branch(candidate, 0x8a76)
    later_o, later_c = branch(original, 0x8a7e), branch(candidate, 0x8a7e)
    m.need(pre_o == pre_c == (1, 14, 10, 0x8a96), 'predecessor branch')
    m.need(later_o == (0, 14, 15, 0x8a96), 'original later branch')
    m.need(later_c == (0, 15, 10, 0x8a96), 'candidate later branch')
    count = 0
    for a4 in range(65536):
        for a0 in (a4, (a4 + 1) & 0xffff, a4 | 0x10000):
            m.need(decision(pre_o, later_o, a4, a0, 0xfffe) ==
                   decision(pre_c, later_c, a4, a0, 0xfffe), 'decision mismatch')
            count += 1
    # Equality on the sole fallthrough path makes the substitution valid for
    # all 32-bit values, not only the examples enumerated above.
    # Swapping the predecessor to BEQ destroys that implication.
    mutant = (0, 14, 10, 0x8a96)
    m.need(decision(mutant, later_o, 0, 0xfffe, 0xfffe) !=
           decision(mutant, later_c, 0, 0xfffe, 0xfffe), 'predecessor mutant not detected')
    return count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', required=True, type=Path)
    a = p.parse_args()
    raw = a.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
    orig, cand, _ = m.construct(m.BIN.read_bytes(), receipt)
    count = inspect(orig, cand)
    print(f'PASS: {count} guard inputs; predecessor BEQ mutant distinguishes branches')
    print('Path argument: predecessor BNE fallthrough implies a4 == a0, so both BEQ conditions agree.')
    print('LIMIT: conditional branch model only; no CPU, ROM, faults or full TX equivalence')


if __name__ == '__main__':
    main()
