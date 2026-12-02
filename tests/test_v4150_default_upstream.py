"""Bounded, read-only instruction evidence for the two default paths."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BINS = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs'
IMAGES = (
    ('ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 0, '13046412', '1307a70b', '9386660b'),
    ('ID-2963-V4.1.50-decoded.bin', '8571763eb876d0314e50e2d547c99f7cdc9eac933f1e6ac5891f9f0c204a0547', 2, '13044412', '1307870b', '9386460b'),
)


def get(image, pc, n):
    off = pc - 0x8000
    if off < 0 or off + n > len(image):
        raise ValueError('outside image')
    return image[off:off+n]


def branch(raw, pc):
    w = int.from_bytes(raw, 'little')
    if len(raw) != 4 or w & 0x7f != 0x63:
        raise ValueError('not a branch')
    imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    if imm & 0x1000:
        imm -= 0x2000
    return (w >> 12 & 7, w >> 15 & 31, w >> 20 & 31, pc + imm)


def jal(raw, pc):
    w = int.from_bytes(raw, 'little')
    if len(raw) != 4 or w & 0x7f != 0x6f:
        raise ValueError('not jal')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & 0x100000:
        imm -= 0x200000
    return (w >> 7 & 31, pc + imm)


def pc_pair(image, pc, reg):
    a = int.from_bytes(get(image, pc, 4), 'little')
    b = int.from_bytes(get(image, pc + 4, 4), 'little')
    if a & 0xfff != (reg << 7 | 0x17) or b & 0xfffff != (reg << 15 | reg << 7 | 0x13):
        raise ValueError('unexpected pair')
    imm = b >> 20
    if imm & 0x800:
        imm -= 0x1000
    return (pc + (a & 0xfffff000) + imm) & 0xffffffff


class Upstream(unittest.TestCase):
    def test_images_and_flow(self):
        for name, digest, d, s0addi, a4addi, a3addi in IMAGES:
            with self.subTest(image=name):
                image = (BINS / name).read_bytes()
                self.assertEqual(len(image), 76800)
                self.assertEqual(hashlib.sha256(image).hexdigest(), digest)
                def check(pc, hexbytes):
                    self.assertEqual(get(image, pc+d, len(bytes.fromhex(hexbytes))).hex(), hexbytes)
                # Procedure entry, earlier indirect call and s1 base.
                check(0x1316a, '411126c2b7040400bc4422c41794ff1f' + s0addi + '06c622851306000781458297')
                self.assertEqual(pc_pair(image, 0x13176+d, 8), 0x2000c29c)
                check(0x1318a, '8567fd172311f40085472302f400930710102314f400938741058843fc44')
                check(0x131a8, '114697750000' + ('9385254f' if d == 0 else '9385054f') + '31058297')
                # Caller establishes a4 and a3 then checks bytes in a loop.
                check(0x131e2, '1797ff1f' + a4addi + '9796ff1f' + a3addi + '1306e0058347c700811793f7f70f')
                self.assertEqual(pc_pair(image, 0x131e2+d, 14), 0x2000c29c)
                self.assertEqual(pc_pair(image, 0x131ea+d, 13), 0x2000c2a0)
                check(0x13200, '637ef60eeff07ff6')
                self.assertEqual(branch(get(image, 0x13200+d, 4), 0x13200+d), (7, 12, 15, 0x132fc+d))
                self.assertEqual(jal(get(image, 0x13204+d, 4), 0x13204+d), (1, 0x1316a+d))
                check(0x132fc, '0507e39ce6ee19b7')
                self.assertEqual(branch(get(image, 0x132fe+d, 4), 0x132fe+d), (1, 13, 14, 0x131f6+d))
                # The earlier caller's indirect call is opaque; the loop reads
                # whatever memory it leaves, not assumed ROM-copy semantics.
                check(0x131c2, 'b7070400fc474111b78507081306000706c6938505a01795ff1f')
                self.assertEqual(pc_pair(image, 0x131d8+d, 10), 0x2000c29c)
                check(0x131e0, '8297')

    def test_branch_predicate_exhaustive(self):
        for value in range(256):
            valid = ((value - 32) & 255) <= 94
            self.assertEqual(valid, 32 <= value <= 126)
        for bad in range(4):
            values = [32, 126, 65, 90]
            values[bad] = 127
            self.assertTrue(any(not 32 <= v <= 126 for v in values))
        self.assertFalse(any(not 32 <= v <= 126 for v in (32, 126, 65, 90)))

    def test_reject_wrong_instructions(self):
        for decode in (branch, jal):
            for raw in (b'', bytes(4), bytes.fromhex('8297')):
                with self.assertRaises(ValueError):
                    decode(raw, 0x13200)
        self.assertNotEqual(branch(bytes.fromhex('637ef60e'), 0x13202)[3], 0x132fc)
        with self.assertRaises(ValueError):
            get(b'1234', 0x7fff, 1)


if __name__ == '__main__':
    unittest.main()
