"""Bounded static checks on selected upstream sites; not a CPU emulator."""
import hashlib
from pathlib import Path
import unittest

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {0x14446: '9307900b6381f574', 0x14066: 'aa8432843689',
           0x8a36: '83d6e108173600201306e6f983c5410a4e85efb0e060'}


def window(image, pc, length):
    if hashlib.sha256(image).hexdigest() != SHA:
        raise ValueError('image hash mismatch')
    return image[pc - 0x8000:pc - 0x8000 + length]


def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def branch_target(pc, word):
    if (word & 0x707f) != 0x63:  # BEQ
        raise ValueError('not BEQ')
    delta = ((word >> 31 & 1) << 12 | (word >> 7 & 1) << 11 |
             (word >> 25 & 63) << 5 | (word >> 8 & 15) << 1)
    return (pc + sign(delta, 13)) & 0xffffffff


def jal_target(pc, word):
    if word & 0x7f != 0x6f:
        raise ValueError('not JAL')
    delta = ((word >> 31 & 1) << 20 | (word >> 12 & 255) << 12 |
             (word >> 20 & 1) << 11 | (word >> 21 & 1023) << 1)
    return (pc + sign(delta, 21)) & 0xffffffff


class StaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = IMAGE.read_bytes()

    def test_exact_windows_and_image_identity(self):
        for pc, expected in WINDOWS.items():
            with self.subTest(pc=hex(pc)):
                self.assertEqual(window(self.image, pc, len(bytes.fromhex(expected))).hex(), expected)
        for offset in (0, 0x14446 - 0x8000, len(self.image) - 1):
            changed = bytearray(self.image); changed[offset] ^= 1
            with self.assertRaisesRegex(ValueError, 'image hash mismatch'):
                window(changed, 0x14446, 8)

    def test_branch_operands_and_target(self):
        raw = window(self.image, 0x14446, 8)
        li, branch = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
        self.assertEqual(((li & 127), (li >> 7 & 31), (li >> 15 & 31), sign(li >> 20, 12)), (0x13, 15, 0, 185))
        self.assertEqual(((branch >> 15 & 31), (branch >> 20 & 31)), (11, 15))
        self.assertEqual(branch_target(0x1444a, branch), 0x14b8c)
        self.assertNotEqual(branch_target(0x1444a, branch ^ (1 << 8)), 0x14b8c)

    def test_one_caller_address_and_jump(self):
        raw = window(self.image, 0x8a36, 22)
        auipc = int.from_bytes(raw[4:8], 'little'); addi = int.from_bytes(raw[8:12], 'little')
        self.assertEqual((auipc & 127, auipc >> 7 & 31), (0x17, 12))
        self.assertEqual((addi & 0x707f, addi >> 7 & 31, addi >> 15 & 31), (0x13, 12, 12))
        self.assertEqual((0x8a3a + (auipc & 0xfffff000) + sign(addi >> 20, 12)) & 0xffffffff, 0x2000b9d8)
        jal = int.from_bytes(raw[18:22], 'little')
        self.assertEqual(jal >> 7 & 31, 1)
        self.assertEqual(jal_target(0x8a48, jal), 0x14056)
        self.assertNotEqual(jal_target(0x8a48, jal ^ (1 << 21)), 0x14056)


if __name__ == '__main__':
    unittest.main()
