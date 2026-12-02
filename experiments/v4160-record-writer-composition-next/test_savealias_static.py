"""Static rasm2 cross-check of selected SAVEALIAS instructions; not CPU execution."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Set RASM2 to the intended executable when it is not on PATH.
RASM2 = os.environ.get('RASM2', 'rasm2')
# Independently specified selected rows, not an execution trace.
EXPECTED = {
    0x12a08: (2, '7971', 'addi', 'sp,sp,-48'),
    0x12a0a: (2, '22d4', 'sw', 's0,40(sp)'),
    0x12a0c: (2, '06d6', 'sw', 'ra,44(sp)'),
    0x18d4e: (4, '03a70718', 'lw', 'a4,384(a5)'),
    0x18d52: (4, '13671700', 'ori', 'a4,a4,1'),
    0x18d56: (4, '23a0e718', 'sw', 'a4,384(a5)'),
    0x18ccc: (4, '03a70718', 'lw', 'a4,384(a5)'),
    0x18cd0: (2, '058b', 'andi', 'a4,a4,1'),
    0x18cd2: (4, '23a0e718', 'sw', 'a4,384(a5)'),
    0x18cde: (2, '41e6', 'bnez', 'a2,0x18d66'),
    0x18ce0: (2, '9841', 'lw', 'a4,0(a1)'),
    0x18ce2: (4, '03a60718', 'lw', 'a2,384(a5)'),
    0x18ce6: (2, '5607', 'slli', 'a4,a4,0x15'),
    0x18ce8: (2, '498f', 'or', 'a4,a4,a0'),
    0x18cea: (2, '518f', 'or', 'a4,a4,a2'),
    0x18cec: (4, '23a0e718', 'sw', 'a4,384(a5)'),
    0x18cf0: (4, '03c7a500', 'lbu', 'a4,10(a1)'),
    0x18cf4: (2, '3d8b', 'andi', 'a4,a4,15'),
    0x18cf6: (4, '2385e500', 'sb', 'a4,10(a1)'),
    0x18cfa: (4, '03a64718', 'lw', 'a2,388(a5)'),
    0x18cfe: (2, '419a', 'andi', 'a2,a2,-16'),
    0x18d00: (4, '23a2c718', 'sw', 'a2,388(a5)'),
    0x18d04: (4, '03a64718', 'lw', 'a2,388(a5)'),
    0x18d08: (2, '518f', 'or', 'a4,a4,a2'),
    0x18d0a: (4, '23a2e718', 'sw', 'a4,388(a5)'),
    0x12a5e: (2, 'b250', 'lw', 'ra,44(sp)'),
    0x12a60: (2, '2254', 'lw', 's0,40(sp)'),
    0x12a62: (2, '4561', 'addi', 'sp,sp,48'),
    0x12a64: (2, '8280', 'ret', ''),
}
ROW = re.compile(r'^\s*(0x[0-9a-f]+)\s+([24])\s+([0-9a-f]+)\s+([a-z][a-z0-9.]*)\s*(.*?)\s*$')


def get_image():
    data = IMAGE.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('BIN identity mismatch')
    return data


def check_row(image, pc, output):
    width, raw, mnemonic, operands = EXPECTED[pc]
    if image[pc-0x8000:pc-0x8000+width].hex() != raw:
        raise ValueError('instruction byte mismatch at %#x' % pc)
    lines = output.splitlines()
    match = ROW.fullmatch(lines[0]) if len(lines) == 1 else None
    if not match:
        raise ValueError('malformed rasm2 output')
    addr, size, actual_raw, actual_mnemonic, actual_operands = match.groups()
    actual = (int(addr, 16), int(size), actual_raw, actual_mnemonic,
              re.sub(r'\s+', '', actual_operands))
    if actual != (pc, width, raw, mnemonic, operands):
        raise ValueError('instruction mismatch at %#x' % pc)


def disassemble(image, pc):
    width = EXPECTED[pc][0]
    try:
        return subprocess.run([RASM2, '-a', 'riscv', '-b', '32', '-s', hex(pc), '-D',
                               image[pc-0x8000:pc-0x8000+width].hex()],
                              capture_output=True, text=True, check=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError('rasm2 unavailable or failed') from exc


class SaveAliasStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = get_image()
        cls.outputs = {pc: disassemble(cls.image, pc) for pc in EXPECTED}

    def test_original_instructions(self):
        for pc in EXPECTED:
            with self.subTest(pc=hex(pc)):
                check_row(self.image, pc, self.outputs[pc])

    def test_bytes_and_decoded_rows_fail_closed(self):
        for pc, (width, _, _, _) in EXPECTED.items():
            for offset in range(width):
                changed = bytearray(self.image)
                changed[pc-0x8000+offset] ^= 1
                with self.subTest(pc=hex(pc), offset=offset):
                    with self.assertRaisesRegex(ValueError, 'instruction byte mismatch'):
                        check_row(changed, pc, self.outputs[pc])
            with self.subTest(pc=hex(pc), output='wrong instruction'):
                with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                    check_row(self.image, pc, self.outputs[pc].strip() + ' x')
        with self.assertRaisesRegex(ValueError, 'malformed rasm2 output'):
            check_row(self.image, 0x12a64, '')

    def test_image_identity_fails_closed(self):
        corrupted = bytearray(self.image)
        corrupted[-1] ^= 1
        for data in (bytes(corrupted), self.image[:-1]):
            with self.subTest(length=len(data)):
                with mock.patch.object(Path, 'read_bytes', return_value=data):
                    with self.assertRaisesRegex(ValueError, 'BIN identity mismatch'):
                        get_image()


class ToolFailureTests(unittest.TestCase):
    def test_missing_tool_fails(self):
        with mock.patch('subprocess.run', side_effect=FileNotFoundError()):
            with self.assertRaisesRegex(RuntimeError, 'rasm2 unavailable or failed'):
                disassemble(bytes(76800), 0x12a64)


if __name__ == '__main__':
    unittest.main(verbosity=2)
