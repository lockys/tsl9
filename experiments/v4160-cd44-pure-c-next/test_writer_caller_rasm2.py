"""Offline independent rasm2 cross-check of the writer/caller instruction windows."""
import hashlib
from pathlib import Path
import re
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RASM2 = r'C:\Users\locky\Tools\radare2\bin\rasm2.exe'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000

# rasm2 uses unprefixed aliases for compressed instructions. End addresses are exclusive.
# Tuples are (address, byte length, mnemonic, operands); targets are absolute PCs.
LEDGER = {
    (0xcc8c, 0xcca2): (
        (0xcc8c, 2, 'addi', 'sp, sp, -32'),
        (0xcc8e, 2, 'sw', 's0, 24(sp)'),
        (0xcc90, 2, 'sw', 'a1, 12(sp)'),
        (0xcc92, 2, 'sw', 'ra, 28(sp)'),
        (0xcc94, 2, 'mv', 's0, a0'),
        (0xcc96, 4, 'auipc', 'a5, 0x1ffff'),
        (0xcc9a, 4, 'sb', 'zero, 659(a5)'),
        (0xcc9e, 4, 'jal', 'ra, 0xc7aa'),
    ),
    (0xc7aa, 0xc7b4): (
        (0xc7aa, 4, 'auipc', 'a4, 0x1ffff'),
        (0xc7ae, 4, 'sb', 'a0, 1916(a4)'),
        (0xc7b2, 2, 'bnez', 'a0, 0xc7e6'),
    ),
}
LINE = re.compile(r'^\s*(0x[0-9a-f]+)\s+(\d+)\s+([0-9a-f]+)\s+(\S+)\s+(.+?)\s*$', re.I)


def check_image_identity(image):
    if len(image) != 76800 or hashlib.sha256(image).hexdigest() != SHA256:
        raise ValueError('BIN identity mismatch')


def decode_window(image, bounds):
    """Disassemble exactly the supplied in-memory window."""
    start, end = bounds
    data = bytes(image[start - BASE:end - BASE])
    if len(data) != end - start:
        raise ValueError('truncated window')
    result = subprocess.run(
        [RASM2, '-a', 'riscv', '-b', '32', '-s', hex(start), '-D', data.hex()],
        capture_output=True, text=True, check=True, timeout=10,
    )
    rows = []
    for line in result.stdout.splitlines():
        match = LINE.fullmatch(line)
        if not match:
            raise ValueError('invalid rasm2 output: ' + line)
        address, size, encoded, mnemonic, operands = match.groups()
        address, size = int(address, 16), int(size)
        offset = address - start
        if offset < 0 or size not in (2, 4) or data[offset:offset + size].hex() != encoded.lower():
            raise ValueError('invalid rasm2 instruction bytes')
        rows.append((address, size, mnemonic.lower(), ' '.join(operands.lower().split())))
    return tuple(rows)


def compare_rows(rows, expected):
    if len(rows) != len(expected):
        raise ValueError(f'disassembly mismatch: row count expected {len(expected)}, got {len(rows)}')
    for actual, wanted in zip(rows, expected):
        if actual != wanted:
            raise ValueError(f'disassembly mismatch: expected {wanted!r}, got {actual!r}')


def check_window(image, bounds):
    compare_rows(decode_window(image, bounds), LEDGER[bounds])


class WriterCallerRasm2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = BIN.read_bytes()
        check_image_identity(cls.image)

    def test_original_windows(self):
        for bounds in LEDGER:
            with self.subTest(bounds=bounds):
                check_window(self.image, bounds)

    def test_identity(self):
        image = bytearray(self.image)
        image[0] ^= 1
        with self.assertRaisesRegex(ValueError, '^BIN identity mismatch$'):
            check_image_identity(image)
        with self.assertRaisesRegex(ValueError, '^BIN identity mismatch$'):
            check_image_identity(self.image[:-1])

    def test_mutations_use_same_disassembly_check(self):
        # Register/immediate changes, including both control-flow destinations.
        for pc, byte, mask, bounds in (
            (0xcc8c, 0, 0x04, (0xcc8c, 0xcca2)),
            (0xcc9a, 3, 0x01, (0xcc8c, 0xcca2)),
            (0xcc9e, 2, 0x10, (0xcc8c, 0xcca2)),
            (0xc7ae, 3, 0x01, (0xc7aa, 0xc7b4)),
            (0xc7b2, 0, 0x04, (0xc7aa, 0xc7b4)),
        ):
            with self.subTest(pc=hex(pc)):
                image = bytearray(self.image)
                image[pc - BASE + byte] ^= mask
                with self.assertRaisesRegex(ValueError, '^disassembly mismatch: expected'):
                    check_window(image, bounds)

    def test_target_mutations_are_isolated(self):
        for pc, byte, mask, bounds, target in (
            (0xcc9e, 2, 0x10, (0xcc8c, 0xcca2), 'ra, 0xbfaa'),
            (0xc7b2, 0, 0x04, (0xc7aa, 0xc7b4), 'a0, 0xc7c6'),
        ):
            with self.subTest(pc=hex(pc)):
                image = bytearray(self.image)
                image[pc - BASE + byte] ^= mask
                expected = list(LEDGER[bounds])
                index = next(i for i, row in enumerate(expected) if row[0] == pc)
                original = expected[index]
                expected[index] = (*original[:3], target)
                rows = decode_window(image, bounds)
                self.assertEqual(rows, tuple(expected))
                with self.assertRaises(ValueError) as caught:
                    check_window(image, bounds)
                self.assertIn(repr(original), str(caught.exception))
                self.assertIn(repr(expected[index]), str(caught.exception))
                # Synthetic control isolates the comparator from byte decoding.
                with self.assertRaises(ValueError) as caught:
                    compare_rows(tuple(expected), LEDGER[bounds])
                self.assertIn(repr(original), str(caught.exception))
                self.assertIn(repr(expected[index]), str(caught.exception))

    def test_subprocess_failures_are_not_accepted(self):
        bounds = (0xcc8c, 0xcca2)
        for error in (FileNotFoundError('missing rasm2'),
                      subprocess.CalledProcessError(1, 'rasm2'),
                      subprocess.TimeoutExpired('rasm2', 10)):
            with self.subTest(error=type(error).__name__):
                with patch('subprocess.run', side_effect=error):
                    with self.assertRaises(type(error)):
                        check_window(self.image, bounds)
        with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0, '', '')):
            with self.assertRaisesRegex(ValueError, '^disassembly mismatch: row count expected 8, got 0$'):
                check_window(self.image, bounds)
        with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0, 'garbage\n', '')):
            with self.assertRaisesRegex(ValueError, '^invalid rasm2 output:'):
                check_window(self.image, bounds)


if __name__ == '__main__':
    unittest.main()
