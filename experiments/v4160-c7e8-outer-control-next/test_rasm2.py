"""Pinned bytes and independently specified static disassembly for the outer path."""
import hashlib
from pathlib import Path
import re
import subprocess
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
RASM2 = r'C:\Users\locky\Tools\radare2\bin\rasm2.exe'
START, END = 0xc832, 0xc852
# Fixed independently of the live rasm2 output; addresses are guest addresses.
EXPECTED = {
    0xc832: (2, '5000', 'addi', 'a2,sp,4'),
    0xc834: (2, 'a145', 'li', 'a1,8'),
    0xc836: (2, '0545', 'li', 'a0,1'),
    0xc838: (4, 'efb01fa7', 'jal', 'ra,0x82a8'),
    0xc83c: (4, '83476100', 'lbu', 'a5,6(sp)'),
    0xc840: (2, '89cb', 'beqz', 'a5,0xc852'),
    0xc842: (4, '33358000', 'snez', 'a0,s0'),
    0xc846: (2, '0505', 'addi', 'a0,a0,1'),
    0xc848: (4, 'ef30002b', 'jal', 'ra,0xfaf8'),
    0xc84c: (2, '4800', 'addi', 'a0,sp,4'),
    0xc84e: (4, 'ef30e022', 'jal', 'ra,0xfa7c'),
}
ROW = re.compile(r'^\s*(0x[0-9a-f]+)\s+([24])\s+([0-9a-f]+)\s+([a-z][a-z0-9.]*)\s*(.*?)\s*$')


def image_bytes():
    data = IMAGE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise RuntimeError('firmware SHA-256 mismatch')
    return data


def parse(text):
    rows = {}
    for line in text.splitlines():
        match = ROW.fullmatch(line)
        if not match:
            raise RuntimeError('malformed rasm2 row: %r' % line)
        address, width, raw, mnemonic, operands = match.groups()
        address, width = int(address, 16), int(width)
        if address in rows or len(raw) != width * 2:
            raise RuntimeError('duplicate address or invalid width at %#x' % address)
        rows[address] = (width, raw, mnemonic, re.sub(r'\s+', '', operands))
    return rows


def disassemble(data):
    try:
        result = subprocess.run([RASM2, '-a', 'riscv', '-b', '32', '-s', hex(START),
                                 '-D', data.hex()], capture_output=True, text=True,
                                timeout=15, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError('rasm2 unavailable or failed: %s' % exc) from exc
    return parse(result.stdout)


def check_window(data, rows):
    if len(data) != END - START:
        raise RuntimeError('window length mismatch')
    pc = START
    while pc < END:
        if pc not in EXPECTED or pc not in rows:
            raise RuntimeError('missing instruction at %#x' % pc)
        expected = EXPECTED[pc]
        if data[pc-START:pc-START+expected[0]].hex() != expected[1]:
            raise RuntimeError('byte mismatch at %#x' % pc)
        if rows[pc] != expected:
            raise RuntimeError('instruction mismatch at %#x' % pc)
        pc += expected[0]
    if pc != END or set(rows) != set(EXPECTED):
        raise RuntimeError('extra or incomplete instructions')
    return rows


def checked_rows(image):
    data = image[START-0x8000:END-0x8000]
    return check_window(data, disassemble(data))


class StaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = image_bytes()
        cls.data = cls.image[START-0x8000:END-0x8000]
        cls.rows = disassemble(cls.data)

    def test_fixed_window(self):
        check_window(self.data, self.rows)

    def test_byte_and_semantic_mutations(self):
        for pc in EXPECTED:
            for offset in range(EXPECTED[pc][0]):
                with self.subTest(pc=hex(pc), offset=offset, kind='byte'):
                    data = bytearray(self.data)
                    data[pc-START+offset] ^= 1
                    with self.assertRaisesRegex(RuntimeError, 'byte mismatch at %#x' % pc):
                        check_window(data, self.rows)
            for field in (2, 3):
                with self.subTest(pc=hex(pc), field=field):
                    rows = self.rows.copy()
                    row = list(rows[pc]); row[field] += '_mutated'; rows[pc] = tuple(row)
                    with self.assertRaisesRegex(RuntimeError, 'instruction mismatch at %#x' % pc):
                        check_window(self.data, rows)

    def test_missing_extra_and_tool_failure(self):
        rows = self.rows.copy(); del rows[START]
        with self.assertRaisesRegex(RuntimeError, 'missing instruction at 0xc832'):
            check_window(self.data, rows)
        rows = self.rows.copy(); rows[END] = (2, '8947', 'li', 'a5,2')
        with self.assertRaisesRegex(RuntimeError, 'extra or incomplete instructions'):
            check_window(self.data, rows)
        with mock.patch('subprocess.run', side_effect=FileNotFoundError('missing')):
            with self.assertRaisesRegex(RuntimeError, 'rasm2 unavailable or failed: missing'):
                disassemble(self.data)
        with self.assertRaisesRegex(RuntimeError, 'malformed rasm2 row'):
            parse('invalid')


if __name__ == '__main__':
    unittest.main()
