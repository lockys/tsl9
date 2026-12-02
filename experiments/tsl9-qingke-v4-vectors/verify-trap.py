"""Offline, bounded mode-3 table comparison; not a hardware trap simulator."""
from pathlib import Path
import hashlib
import unittest

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# SDK names and numbers are conditional on the saved WCH header provenance.
SLOTS = {36: 0x12c24, 39: 0x16fb6, 45: 0x979e, 63: 0x1873e, 64: 0x8498}


def word(image, address):
    offset = address - 0x8000
    if offset < 0 or offset + 4 > len(image):
        raise ValueError('word outside captured image')
    return int.from_bytes(image[offset:offset + 4], 'little')


def reset_mtvec(image):
    # Exact instruction encodings bind PC-relative calculation and CSR target.
    expected = (0xffff0297, 0x92828293, 0x0032e293, 0x30529073)
    if tuple(word(image, pc) for pc in range(0x18710, 0x18720, 4)) != expected:
        raise ValueError('unrecognised reset sequence')
    return (0x18710 - 0x10000 - 0x6d8) | 3


def compare(image, mtvec, number, *, ordinary_irq, vtf_disabled):
    # Caller supplies premises; no assertion that these conditions held on hardware.
    if mtvec != 0x803b or not ordinary_irq or not vtf_disabled or number not in SLOTS:
        raise ValueError('outside supported conditional comparison')
    address = (mtvec & ~3) + 4 * number
    value = word(image, address)
    if value != SLOTS[number]:
        raise ValueError('unexpected captured vector word')
    return address, value


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = IMAGE.read_bytes()
        if hashlib.sha256(cls.image).hexdigest() != PIN:
            raise ValueError('original image SHA-256 mismatch')

    def test_original(self):
        self.assertEqual(reset_mtvec(self.image), 0x803b)
        for n, expected in SLOTS.items():
            self.assertEqual(compare(self.image, reset_mtvec(self.image), n, ordinary_irq=True, vtf_disabled=True), (0x8038 + 4*n, expected))

    def test_reject_unestablished_routes(self):
        for mode, number, irq, vtf in [(0x8038, 36, True, True), (0x8039, 36, True, True), (0x803b, 5, False, True), (0x803b, 65, True, True), (0x803b, 36, True, False)]:
            with self.subTest(mode=mode, number=number, irq=irq, vtf=vtf), self.assertRaises(ValueError):
                compare(self.image, mode, number, ordinary_irq=irq, vtf_disabled=vtf)

    def test_mutations_and_truncation(self):
        bad = bytearray(self.image)
        bad[0x10718] ^= 1
        with self.assertRaises(ValueError):
            reset_mtvec(bad)
        bad = bytearray(self.image)
        bad[0xc8] ^= 1
        with self.assertRaises(ValueError):
            compare(bad, 0x803b, 36, ordinary_irq=True, vtf_disabled=True)
        with self.assertRaises(ValueError):
            compare(self.image[:0xc8], 0x803b, 36, ordinary_irq=True, vtf_disabled=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
