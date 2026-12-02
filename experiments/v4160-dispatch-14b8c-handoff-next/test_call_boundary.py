"""Static call-boundary vectors; no callee is executed."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PC = 0x14ba8


def decode_jal(word, pc):
    if not 0 <= word <= 0xffffffff or word & 0x7f != 0x6f:
        raise ValueError('not a JAL')
    imm = (((word >> 31) & 1) << 20 | ((word >> 21) & 0x3ff) << 1 |
           ((word >> 20) & 1) << 11 | ((word >> 12) & 0xff) << 12)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (word >> 7) & 31, (pc + imm) & 0xffffffff, (pc + 4) & 0xffffffff


class CallBoundary(unittest.TestCase):
    def test_original_instruction_and_mutations(self):
        image = IMAGE.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), SHA)
        raw = image[PC - 0x8000:PC - 0x8000 + 4]
        self.assertEqual(raw, bytes.fromhex('ef20b07e'))
        word = int.from_bytes(raw, 'little')
        self.assertEqual(decode_jal(word, PC), (1, 0x17b92, 0x14bac))
        self.assertEqual(decode_jal(word ^ (1 << 7), PC), (0, 0x17b92, 0x14bac))
        self.assertEqual(decode_jal(word ^ (1 << 21), PC), (1, 0x17b90, 0x14bac))
        with self.assertRaises(ValueError):
            decode_jal(word ^ 1, PC)

    def test_signed_backward_offset(self):
        # jal x1,-2, a synthetic instruction, decoded at an address near wrap.
        word = 0xfffff0ef
        self.assertEqual(decode_jal(word, 0), (1, 0xfffffffe, 4))

    def test_synthetic_immediate_boundaries_and_registers(self):
        # Construct JAL words, including PC wrap; sequential_pc is not a write
        # to x0 when rd == 0. These are encoding tests, not firmware execution.
        for displacement in (-1048576, -4098, -4096, -2, 0, 2, 2048, 4096, 1048574):
            imm = displacement & 0x1fffff
            for rd in (0, 1, 5, 31):
                word = (0x6f | rd << 7 | ((imm >> 12) & 0xff) << 12 |
                        ((imm >> 11) & 1) << 20 | ((imm >> 1) & 0x3ff) << 21 |
                        ((imm >> 20) & 1) << 31)
                for pc in (0, 0x14ba8, 0xfffffffe):
                    with self.subTest(displacement=displacement, rd=rd, pc=pc):
                        self.assertEqual(decode_jal(word, pc),
                                         (rd, (pc + displacement) & 0xffffffff,
                                          (pc + 4) & 0xffffffff))


if __name__ == '__main__':
    unittest.main()
