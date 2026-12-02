#!/usr/bin/env python3
"""Independent NDK disassembly check; no firmware instructions are executed."""
import argparse
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

BODY = bytes.fromhex('b747024003a7c72023a607200f10000001c599c1814711e6b747024023a6e7208280b386f50003c80600b306f500850723800601e317f6fec5b7')
EXPECTED = [
    (0x00, 'lui', 'a5,0x40024'), (0x04, 'lw', 'a4,0x20c(a5)'),
    (0x08, 'sw', 'zero,0x20c(a5)'), (0x0c, 'fence.i', ''),
    (0x10, 'beqz', 'a0,0x18'), (0x12, 'beqz', 'a1,0x18'),
    (0x14, 'li', 'a5,0x0'), (0x16, 'bnez', 'a2,0x22'),
    (0x18, 'lui', 'a5,0x40024'), (0x1c, 'sw', 'a4,0x20c(a5)'),
    (0x20, 'ret', ''), (0x22, 'add', 'a3,a1,a5'),
    (0x26, 'lbu', 'a6,0x0(a3)'), (0x2a, 'add', 'a3,a0,a5'),
    (0x2e, 'addi', 'a5,a5,0x1'), (0x30, 'sb', 'a6,0x0(a3)'),
    (0x34, 'bne', 'a2,a5,0x22'), (0x38, 'j', '0x18'),
]


def decode(body, clang, objdump, directory):
    source = directory / 'helper.s'
    obj = directory / 'helper.o'
    source.write_text('.text\n.globl helper\nhelper:\n.byte ' +
                      ','.join(hex(b) for b in body) + '\n', encoding='ascii')
    subprocess.run([str(clang), '--target=riscv32', '-march=rv32imac_zifencei',
                    '-c', str(source), '-o', str(obj)], check=True, capture_output=True)
    text = subprocess.run([str(objdump), '-d', '--no-show-raw-insn', str(obj)],
                          check=True, capture_output=True, text=True).stdout
    result = []
    for line in text.splitlines():
        match = re.match(r'^\s*([0-9a-f]+):\s+([\w.]+)\s*(.*?)\s*$', line)
        if match:
            operands = re.sub(r'\s*<[^>]*>.*$', '', match.group(3))
            result.append((int(match.group(1), 16), match.group(2),
                           re.sub(r'\s+', '', operands)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang', type=Path, required=True, help='NDK clang executable')
    parser.add_argument('--objdump', type=Path, required=True, help='NDK llvm-objdump executable')
    parser.add_argument('--carrier', type=Path, help='optional full reference carrier')
    args = parser.parse_args()
    assert hashlib.sha256(BODY).hexdigest() == '558a82658cb54901945d4c2884f2e87e763f64d57c0cafa831307beb44ae0c36'
    if args.carrier:
        carrier = args.carrier.read_bytes()
        if hashlib.sha256(carrier).hexdigest() != '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22' or carrier[0x5a2:0x5dc] != BODY:
            raise ValueError('carrier identity or helper bytes mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        actual = decode(BODY, args.clang, args.objdump, directory)
        if actual != EXPECTED:
            raise ValueError(f'disassembly mismatch: {actual!r}')
        # Distinct register/immediate/branch mutations must not pass the same oracle.
        for offset, mask in [(4, 0x80), (8, 0x80), (16, 0x04), (46, 0x04), (52, 0x80)]:
            mutant = bytearray(BODY)
            mutant[offset] ^= mask
            if decode(mutant, args.clang, args.objdump, directory) == EXPECTED:
                raise ValueError(f'undetected mutation at {offset:#x}')
    print('NDK decode: 18 instructions match; 5 byte mutations rejected' +
          ('; carrier identity verified' if args.carrier else '; carrier not checked'))


if __name__ == '__main__':
    main()
