"""Compare the V1.31 division helper listing used by helper_reference with LLVM.

Requires LLVM clang and llvm-objdump with RISC-V support; no target execution.
"""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import helper_reference as ref

START, END = 0x6df1a, 0x6e2ac
DIGEST = 'f4060bab83e2fde71bb16115cbc831a37ebc925599da24ca2015d5e4805a73b5'
CUSTOM = {0x6df48: 'fld fa4, 0(a4)', 0x6dffc: 'fld fa3, 0(a4)',
          0x6e09a: 'fld fa4, 0(a5)'}
BRANCH = {'j', 'bnez', 'beqz', 'bltu', 'bleu', 'bgeu', 'beq'}


def normalized(text, pc, relative=False):
    text = text.split('#')[0].strip()
    op, *tail = text.split(None, 1)
    args = [a.strip() for a in tail[0].split(',')] if tail else []
    if op == 'bleu':
        op, args = 'bgeu', [args[1], args[0], args[2]]
    for i, arg in enumerate(args):
        try:
            number = int(arg, 0)
        except ValueError:
            memory = re.fullmatch(r'(-?(?:0x[0-9a-f]+|[0-9]+))\((\w+)\)', arg)
            if memory:
                args[i] = f'{int(memory.group(1), 0)}({memory.group(2)})'
            continue
        if op in BRANCH and i == len(args) - 1 and relative:
            number += START
        args[i] = str(number)
    return op, tuple(args)


def decode(body, clang, objdump, directory):
    source, obj = directory / 'helper.s', directory / 'helper.o'
    source.write_text('.text\n.globl helper\nhelper:\n.byte ' +
                      ','.join(str(b) for b in body) + '\n', encoding='ascii')
    subprocess.run([str(clang), '--target=riscv32', '-march=rv32imafdc', '-c',
                    str(source), '-o', str(obj)], check=True, capture_output=True)
    text = subprocess.run([str(objdump), '-d', '--no-show-raw-insn', str(obj)],
                          check=True, capture_output=True, text=True).stdout
    result = {}
    for line in text.splitlines():
        m = re.match(r'^\s*([0-9a-f]+):\s+([\w.]+)\s*(.*?)\s*$', line)
        if m:
            addr = START + int(m.group(1), 16)
            operands = re.sub(r'\s*<[^>]*>.*$', '', m.group(3))
            result[addr] = normalized(m.group(2) + ' ' + operands, addr, True)
    return result


def compare(ops, decoded):
    expected = {}
    for op in ops:
        pc = op['addr']
        expected[pc] = normalized(CUSTOM.get(pc, op['opcode']), pc)
        if pc in CUSTOM and op['opcode'] != {'fld fa4, 0(a4)': 'qk.c.lbu a4, 0(a4)',
                'fld fa3, 0(a4)': 'qk.c.lbu a3, 0(a4)',
                'fld fa4, 0(a5)': 'qk.c.lbu a4, 0(a5)'}[CUSTOM[pc]]:
            raise ValueError(f'custom listing changed at {pc:#x}')
    if expected != decoded:
        for pc in sorted(expected.keys() | decoded.keys()):
            if expected.get(pc) != decoded.get(pc):
                raise ValueError(f'{pc:#x}: listing {expected.get(pc)} != LLVM {decoded.get(pc)}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--clang', required=True)
    p.add_argument('--objdump', required=True)
    args = p.parse_args()
    program, _ = ref.load()
    ops = list(program.values())
    body = bytes.fromhex(''.join(o['bytes'] for o in ops))
    if len(body) != END - START or hashlib.sha256(body).hexdigest() != DIGEST:
        raise ValueError('fixed helper bytes changed')
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        decoded = decode(body, args.clang, args.objdump, directory)
        compare(ops, decoded)
        # Mutations are applied after the identity check, to the local test inputs.
        for offset in (0, 8, 30, 48, 58):
            mutant = bytearray(body)
            mutant[offset] ^= 4
            try:
                compare(ops, decode(mutant, args.clang, args.objdump, directory))
            except ValueError:
                pass
            else:
                raise ValueError(f'undetected byte mutation at {offset:#x}')
        for index, opcode in ((0, 'mv a5, a2'), (4, 'bnez a3, 0x6e07a'),
                              (15, 'qk.c.lbu a3, 0(a4)')):
            mutated = [dict(o) for o in ops]
            mutated[index]['opcode'] = opcode
            try:
                compare(mutated, decoded)
            except ValueError:
                pass
            else:
                raise ValueError(f'undetected listing mutation at index {index}')
    print(f'LLVM: {len(ops)} instructions matched; 5 byte and 3 listing mutations rejected; 3 custom loads conditional')


if __name__ == '__main__':
    main()
