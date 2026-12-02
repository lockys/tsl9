"""Offline, bounded comparison of two decoded settings call sites."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BINS = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs'
BASE = 0x8000
IMAGES = (
    ('ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 0x131a8, '1146977500009385254f31058297'),
    ('ID-2963-V4.1.50-decoded.bin', '8571763eb876d0314e50e2d547c99f7cdc9eac933f1e6ac5891f9f0c204a0547', 0x131aa, '1146977500009385054f31058297'),
)


def window(image, address, size):
    offset = address - BASE
    if offset < 0 or offset + size > len(image):
        raise ValueError('outside image')
    return image[offset:offset + size]


def decode_site(code, address):
    # Only this exact compressed-instruction context is admitted; AUIPC/ADDI
    # are decoded separately so incorrect registers/immediates are rejected.
    if len(code) != 14 or code[:2] != b'\x11\x46' or code[10:] != bytes.fromhex('31058297'):
        raise ValueError('unexpected compressed instructions')
    auipc = int.from_bytes(code[2:6], 'little')
    addi = int.from_bytes(code[6:10], 'little')
    if auipc & 0xfff != 0x597 or addi & 0xfffff != 0x58593:
        raise ValueError('unexpected AUIPC/ADDI registers or opcode')
    imm = addi >> 20
    if imm & 0x800:
        imm -= 0x1000
    return ((address + 2 + (auipc & 0xfffff000) + imm) & 0xffffffff, 4, 12, 15)


class DefaultCrossVersion(unittest.TestCase):
    def test_original_images_and_site(self):
        for filename, digest, address, raw in IMAGES:
            with self.subTest(filename=filename):
                image = (BINS / filename).read_bytes()
                self.assertEqual(len(image), 76800)
                self.assertEqual(hashlib.sha256(image).hexdigest(), digest)
                code = window(image, address, 14)
                self.assertEqual(code.hex(), raw)
                self.assertEqual(decode_site(code, address), (0x1a69c, 4, 12, 15))
                self.assertEqual(window(image, 0x1a69c, 5), b'1234\0')
                self.assertEqual(image.count(b'1234\0'), 1)

    def test_negative_mutations_and_address(self):
        code = bytes.fromhex(IMAGES[0][3])
        self.assertNotEqual(decode_site(code, 0x131aa)[0], 0x1a69c)
        changed = bytearray(code)
        changed[9] ^= 0x10  # ADDI immediate, not opcode
        self.assertNotEqual(decode_site(changed, 0x131a8)[0], 0x1a69c)
        for i in (0, 2, 6, 10, 12):
            changed = bytearray(code)
            changed[i] ^= 1
            with self.subTest(offset=i), self.assertRaises(ValueError):
                decode_site(changed, 0x131a8)
        with self.assertRaises(ValueError):
            decode_site(code[:-1], 0x131a8)
        with self.assertRaises(ValueError):
            window(b'1234', BASE - 1, 1)
        with self.assertRaises(ValueError):
            window(b'1234', BASE + 4, 1)


if __name__ == '__main__':
    unittest.main()
