"""Offline static windows and a bounded, non-ISA model; no firmware execution."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x13346: bytes.fromhex('757106c722c54ac1cede'),
    0x1339c: bytes.fromhex('c169'),
    0x133b4: bytes.fromhex('0149f919d68b054b37040400138a410593142900b3879a0003d72700638ee91c03c757001377f70f6318071c83c74700a30b610193f7f70f638f071cefc0afe38347710106055d8da30ba100ef701fdb834771010a055d8da30ba100efc06fe20347710183c751169207d98f0e05c98fa30bf100ef700fd4'),
}

def check_window(image, pc, expected):
    return image[pc - 0x8000:pc - 0x8000 + len(expected)] == expected


def check_windows(image):
    required = {0x13346: 10, 0x1339c: 2, 0x133b4: 0x78}
    return ({pc: len(raw) for pc, raw in WINDOWS.items()} == required
            and all(check_window(image, pc, expected)
                    for pc, expected in WINDOWS.items()))

def route(handle, mode, active):
    if handle == 0xfffe or mode != 0:
        return 'skip', None
    return ('pack' if active != 0 else 'alternate'), 1

def pack(x, y, z, gp):
    # Each sb truncates to eight bits; calls assumed to return normally.
    b = (1 | (x << 1)) & 255
    b = (b | (y << 2)) & 255
    return (b | (z << 3) | (gp << 4)) & 255

class BoundedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = IMAGE.read_bytes()

    def test_original(self):
        self.assertEqual(len(self.image), 76800)
        self.assertEqual(hashlib.sha256(self.image).hexdigest(), SHA)
        self.assertTrue(check_windows(self.image))

    def test_windows_without_hash_gate(self):
        with patch.dict(WINDOWS, {pc: raw for pc, raw in WINDOWS.items() if pc != 0x13346}, clear=True):
            self.assertFalse(check_windows(self.image))
        with patch.dict(WINDOWS, {0x133b4: WINDOWS[0x133b4][:-1]}):
            self.assertFalse(check_windows(self.image))
        for pc, expected in WINDOWS.items():
            for i in range(len(expected)):
                b = bytearray(self.image)
                b[pc - 0x8000 + i] ^= 1
                self.assertFalse(check_windows(b), (hex(pc), i))
                truncated = self.image[:pc - 0x8000 + i]
                self.assertFalse(check_window(truncated, pc, expected), (hex(pc), i))
        self.assertFalse(check_windows(self.image[:0x1342b - 0x8000]))
        b = bytearray(self.image)
        b[0] ^= 1
        self.assertTrue(check_windows(b))
        self.assertNotEqual(hashlib.sha256(b).hexdigest(), SHA)

    def test_routes(self):
        self.assertEqual(route(1, 0, 1), ('pack', 1))
        self.assertEqual(route(0xfffe, 0, 1), ('skip', None))
        self.assertEqual(route(1, 2, 1), ('skip', None))
        self.assertEqual(route(1, 0, 0), ('alternate', 1))
        self.assertEqual(route(0xffff, 0, 255), ('pack', 1))

    def test_pack_and_unmasked_overlap(self):
        self.assertEqual(pack(1, 1, 1, 1), 0x1f)
        self.assertEqual(pack(0, 0, 0, 0), 1)
        self.assertEqual(pack(0x80, 0x40, 0x20, 0x10), 1)
        # No boolean masking: x=8 sets the same bit as gp=1.
        self.assertEqual(pack(8, 0, 0, 0), pack(0, 0, 0, 1))
        self.assertEqual(pack(2, 0, 0, 0), 5)
        self.assertEqual(pack(0, 2, 0, 0), 9)
        self.assertEqual(pack(0, 0, 2, 0), 17)
        self.assertEqual(pack(0, 0, 0, 2), 33)
        self.assertEqual(pack(0, 0, 0, 0) & 0x20, 0)

if __name__ == '__main__':
    unittest.main()
