#!/usr/bin/env python3
"""Static pinned-image rasm2 cross-check; no execution of firmware."""
import hashlib
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
RASM2 = r'C:\Users\locky\Tools\radare2\bin\rasm2.exe'
START, END = 0xfa7c, 0xfae6  # end exclusive
# Fixed full instruction ledger: address, bytes, mnemonic, complete operands.
EXPECTED = (
    (0xfa7c, '83c7c111', 'lbu', 'a5,284(gp)'),
    (0xfa80, '0547', 'li', 'a4,1'),
    (0xfa82, '6381e704', 'beq', 'a5,a4,0xfac4'),
    (0xfa86, '0947', 'li', 'a4,2'),
    (0xfa88, '6387e704', 'beq', 'a5,a4,0xfad6'),
    (0xfa8c, '0147', 'li', 'a4,0'),
    (0xfa8e, '83474500', 'lbu', 'a5,4(a0)'),
    (0xfa92, '83c6d111', 'lbu', 'a3,285(gp)'),
    (0xfa96, '858b', 'andi', 'a5,a5,1'),
    (0xfa98, '6386f600', 'beq', 'a3,a5,0xfaa4'),
    (0xfa9c, 'a38ef110', 'sb', 'a5,285(gp)'),
    (0xfaa0, '238ff110', 'sb', 'a5,286(gp)'),
    (0xfaa4, '83c7e111', 'lbu', 'a5,286(gp)'),
    (0xfaa8, '83c6d111', 'lbu', 'a3,285(gp)'),
    (0xfaac, '638bf602', 'beq', 'a3,a5,0xfae2'),
    (0xfab0, '13f71700', 'andi', 'a4,a5,1'),
    (0xfab4, '83474500', 'lbu', 'a5,4(a0)'),
    (0xfab8, 'f99b', 'andi', 'a5,a5,-2'),
    (0xfaba, 'd98f', 'or', 'a5,a5,a4'),
    (0xfabc, '2302f500', 'sb', 'a5,4(a0)'),
    (0xfac0, '6f209074', 'j', '0x12a08'),
    (0xfac4, '83474500', 'lbu', 'a5,4(a0)'),
    (0xfac8, 'c59b', 'andi', 'a5,a5,-15'),
    (0xfaca, '93e72700', 'ori', 'a5,a5,2'),
    (0xface, '2302f500', 'sb', 'a5,4(a0)'),
    (0xfad2, '0547', 'li', 'a4,1'),
    (0xfad4, '6dbf', 'j', '0xfa8e'),
    (0xfad6, '83474500', 'lbu', 'a5,4(a0)'),
    (0xfada, 'c59b', 'andi', 'a5,a5,-15'),
    (0xfadc, '93e76700', 'ori', 'a5,a5,6'),
    (0xfae0, 'fdb7', 'j', '0xface'),
    (0xfae2, '79ff', 'bnez', 'a4,0xfac0'),
    (0xfae4, '8280', 'ret', ''),
)
ROW = re.compile(r'^\s*(0x[0-9a-f]+)\s+([24])\s+([0-9a-f]+)\s+([a-z][a-z0-9.]*)\s*(.*?)\s*$')


def image_bytes():
    data = IMAGE.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('image identity mismatch')
    return data


def parse(text):
    rows = {}
    for line in text.splitlines():
        match = ROW.fullmatch(line)
        if not match:
            raise ValueError('malformed rasm2 row: %r' % line)
        address, width, raw, mnemonic, operands = match.groups()
        address, width = int(address, 16), int(width)
        if address in rows or len(raw) != 2 * width:
            raise ValueError('duplicate address or invalid width')
        rows[address] = (width, raw, mnemonic, re.sub(r'\s+', '', operands))
    if not rows:
        raise ValueError('empty rasm2 output')
    return rows


def disassemble(data):
    try:
        result = subprocess.run([RASM2, '-a', 'riscv', '-b', '32', '-s', hex(START),
                                 '-D', data.hex()], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError('rasm2 execution failed') from exc
    if result.returncode != 0 or result.stderr.strip():
        raise ValueError('rasm2 failed: exit %s stderr %r' % (result.returncode, result.stderr))
    return parse(result.stdout)


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def target(pc, raw, mnemonic):
    """Decode the immediate of the actual RV32 B/J and RVC branch/jump bytes."""
    word = int.from_bytes(bytes.fromhex(raw), 'little')
    if len(raw) == 8 and mnemonic == 'beq' and word & 0x7f == 0x63:
        imm = ((word >> 31 & 1) << 12 | (word >> 7 & 1) << 11 |
               (word >> 25 & 0x3f) << 5 | (word >> 8 & 0xf) << 1)
        return pc + signed(imm, 13)
    if len(raw) == 8 and mnemonic == 'j' and word & 0xfff == 0x06f:
        imm = ((word >> 31 & 1) << 20 | (word >> 12 & 0xff) << 12 |
               (word >> 20 & 1) << 11 | (word >> 21 & 0x3ff) << 1)
        return pc + signed(imm, 21)
    if len(raw) == 4 and mnemonic == 'j' and word & 0xe003 == 0xa001:
        imm = ((word >> 12 & 1) << 11 | (word >> 11 & 1) << 4 |
               (word >> 9 & 3) << 8 | (word >> 8 & 1) << 10 |
               (word >> 7 & 1) << 6 | (word >> 6 & 1) << 7 |
               (word >> 3 & 7) << 1 | (word >> 2 & 1) << 5)
        return pc + signed(imm, 12)
    if len(raw) == 4 and mnemonic == 'bnez' and word & 0xe003 == 0xe001:
        imm = ((word >> 12 & 1) << 8 | (word >> 10 & 3) << 3 |
               (word >> 5 & 3) << 6 | (word >> 3 & 3) << 1 |
               (word >> 2 & 1) << 5)
        return pc + signed(imm, 9)
    raise ValueError('unsupported control transfer at %#x' % pc)


def check_window(data, rows):
    if len(data) != END - START:
        raise ValueError('window length mismatch')
    pc = START
    for address, raw, mnemonic, operands in EXPECTED:
        width = len(raw) // 2
        if address != pc or pc + width > END:
            raise ValueError('ledger coverage mismatch')
        if data[pc - START:pc - START + width].hex() != raw:
            raise ValueError('byte mismatch at %#x' % pc)
        if (4 if data[pc - START] & 3 == 3 else 2) != width:
            raise ValueError('instruction width mismatch at %#x' % pc)
        if rows.get(pc) != (width, raw, mnemonic, operands):
            raise ValueError('instruction mismatch at %#x' % pc)
        if mnemonic in ('beq', 'bnez', 'j'):
            if target(pc, raw, mnemonic) != int(operands.rsplit(',', 1)[-1], 16):
                raise ValueError('control target mismatch at %#x' % pc)
        pc += width
    if pc != END or set(rows) != {row[0] for row in EXPECTED}:
        raise ValueError('extra or incomplete instructions')
    return rows


def verify():
    image = image_bytes()
    window = image[START - 0x8000:END - 0x8000]
    return check_window(window, disassemble(window))


def main():
    try:
        rows = verify()
    except (OSError, ValueError) as exc:
        print('CANNOT VERIFY: %s' % exc)
        return 1
    for pc, (width, raw, mnemonic, operands) in rows.items():
        print('%#x %d %s %s %s' % (pc, width, raw, mnemonic, operands))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
