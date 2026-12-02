"""Static rasm2 cross-check; does not import or execute the hand decoder."""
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
LEDGER = Path(__file__).with_name('rasm2-ledger.txt')
WINDOWS = ((0xc7aa, 0xc7e6), (0xc7e8, 0xc80c), (0xc810, 0xc832),
           (0xc852, 0xc88a), (0xfaf8, 0xfafe))
ROW = re.compile(r'^\s*(0x[0-9a-f]+)\s+([24])\s+([0-9a-f]+)\s+([a-z][a-z0-9.]*)\s*(.*?)\s*$')


def parse(text):
    rows = {}
    for line in text.splitlines():
        match = ROW.fullmatch(line)
        if not match:
            raise RuntimeError('malformed rasm2 row: %r' % line)
        address, width, raw, mnemonic, operands = match.groups()
        address, width = int(address, 16), int(width)
        if address in rows or len(raw) != width * 2:
            raise RuntimeError('duplicate address or invalid instruction width at %#x' % address)
        # Branch and jump operands must contain an explicit absolute target.
        if mnemonic in ('beqz', 'bnez', 'jal', 'j'):
            target = operands.split(',')[-1].strip()
            if not re.fullmatch(r'0x[0-9a-f]+', target):
                raise RuntimeError('missing absolute target at %#x' % address)
        rows[address] = (width, raw, mnemonic, re.sub(r'\s+', '', operands))
    return rows


def disassemble(start, data, tool=RASM2):
    try:
        result = subprocess.run([tool, '-a', 'riscv', '-b', '32', '-s', hex(start),
                                 '-D', data.hex()], capture_output=True, text=True,
                                timeout=15, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError('rasm2 unavailable or failed at %s: %s' % (tool, exc)) from exc
    return parse(result.stdout)


def check_window(start, end, data, expected, tool=RASM2):
    if len(data) != end - start:
        raise RuntimeError('truncated window at %#x' % start)
    actual = disassemble(start, data, tool)
    pc = start
    while pc < end:
        if pc not in expected or pc not in actual:
            raise RuntimeError('missing instruction at %#x' % pc)
        row = actual[pc]
        if row != expected[pc] or bytes.fromhex(row[1]) != data[pc-start:pc-start+row[0]]:
            raise RuntimeError('instruction mismatch at %#x: %r != %r' % (pc, row, expected[pc]))
        pc += row[0]
    if pc != end or set(actual) != {a for a in expected if start <= a < end}:
        raise RuntimeError('incomplete or extra disassembly at %#x' % start)
    return actual


class StaticCrossCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = IMAGE.read_bytes()
        if hashlib.sha256(cls.image).hexdigest() != SHA256:
            raise RuntimeError('firmware SHA-256 mismatch')
        cls.expected = parse(LEDGER.read_text(encoding='utf-8'))
        if any(not any(start <= a < end for start, end in WINDOWS) for a in cls.expected):
            raise RuntimeError('ledger contains an instruction outside the windows')

    def window(self, start, end, image=None):
        data = self.image if image is None else image
        return data[start-0x8000:end-0x8000]

    def test_all_windows(self):
        for start, end in WINDOWS:
            with self.subTest(start=hex(start)):
                check_window(start, end, self.window(start, end), self.expected)

    def test_mutated_instructions(self):
        # Bypass the image hash deliberately: test the independent comparator itself.
        for address, replacement in ((0xc7ae, '13000000'), (0xc7c2, '13000000'),
                                     (0xc7c8, '81ef'), (0xc7d0, '13000000'),
                                     (0xc886, '0100'), (0xfaf8, '13000000')):
            with self.subTest(address=hex(address)):
                patched = bytearray(self.image)
                patch = bytes.fromhex(replacement)
                patched[address-0x8000:address-0x8000+len(patch)] = patch
                start, end = next((s, e) for s, e in WINDOWS if s <= address < e)
                with self.assertRaisesRegex(RuntimeError, 'instruction mismatch|missing instruction|malformed'):
                    check_window(start, end, self.window(start, end, patched), self.expected)

    def test_mutated_parsed_semantics(self):
        # Keep addresses, widths and bytes intact so only semantic fields differ.
        start, end = WINDOWS[0]
        data = self.window(start, end)
        actual = disassemble(start, data)
        with mock.patch(__name__ + '.disassemble', return_value=actual) as disassemble_mock:
            self.assertIs(check_window(start, end, data, self.expected), actual)
            disassemble_mock.assert_called_once()
        for address, field, replacement in ((0xc7ae, 2, 'sh'),
                                            (0xc7ae, 3, 'a1,1916(a4)'),
                                            (0xc7b2, 3, 'a0,0xc7e4')):
            with self.subTest(address=hex(address), field=field):
                mutated = actual.copy()
                row = list(mutated[address])
                row[field] = replacement
                mutated[address] = tuple(row)
                with mock.patch(__name__ + '.disassemble', return_value=mutated):
                    with self.assertRaisesRegex(RuntimeError, 'instruction mismatch'):
                        check_window(start, end, data, self.expected)

    def test_unavailable_tool(self):
        with mock.patch('subprocess.run', side_effect=FileNotFoundError('not found')):
            with self.assertRaisesRegex(RuntimeError, 'rasm2 unavailable or failed.*not found'):
                disassemble(0xc7aa, b'\x01\x00', 'missing-rasm2')

    def test_bad_output_and_timeout(self):
        with self.assertRaisesRegex(RuntimeError, 'malformed rasm2 row'):
            parse('not a disassembly')
        with mock.patch('subprocess.run', side_effect=subprocess.TimeoutExpired('rasm2', 15)):
            with self.assertRaisesRegex(RuntimeError, 'rasm2 unavailable or failed'):
                disassemble(0xc7aa, b'\x01\x00')


if __name__ == '__main__':
    unittest.main()
