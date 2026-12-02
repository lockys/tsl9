"""Static evidence for the split VC-BBx byte sequence; no target execution."""
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def inspect(image):
    if len(image) != 76800 or hashlib.sha256(image).hexdigest() != SHA256:
        raise ValueError('unexpected firmware image')
    return inspect_bytes(image)


def inspect_bytes(image):
    """Check selected bytes independently of the whole-image hash gate."""
    at = lambda pc, n: image[pc - 0x8000:pc - 0x8000 + n]
    # Bound the interpretation to these original machine bytes.
    if at(0x11bfe, 18).hex() != '83270b001546d685179500001305659c8297':
        raise ValueError('call-site mismatch')
    if at(0x1a5cc, 8) != b'VC-BBx\0\0':
        raise ValueError('data mismatch')
    hi = int.from_bytes(at(0x11c06, 4), 'little')
    lo = int.from_bytes(at(0x11c0a, 4), 'little')
    assert hi & 0xfff == 0x517 and lo & 0xfffff == 0x50513
    imm = lo >> 20
    if imm & 0x800:
        imm -= 0x1000
    address = (0x11c06 + (hi & 0xfffff000) + imm) & 0xffffffff
    assert address == 0x1a5cc
    return address, at(address, 5), at(address + 5, 3)


class BoundaryTest(unittest.TestCase):
    def test_original(self):
        self.assertEqual(inspect(IMAGE.read_bytes()), (0x1a5cc, b'VC-BB', b'x\0\0'))

    def test_mutations_rejected(self):
        original = IMAGE.read_bytes()
        for pc in (0x11c06, 0x11c0a, 0x1a5cc, 0x1a5d1, 0x1a5d2):
            altered = bytearray(original)
            altered[pc - 0x8000] ^= 1
            with self.subTest(pc=hex(pc)), self.assertRaises(ValueError):
                inspect(altered)

    def test_selected_bytes_rejected_independently(self):
        original = IMAGE.read_bytes()
        for pc in (0x11bfe, 0x11c06, 0x11c0a, 0x11c0e, 0x1a5cc, 0x1a5d1, 0x1a5d3):
            altered = bytearray(original)
            altered[pc - 0x8000] ^= 1
            with self.subTest(pc=hex(pc)), self.assertRaises(ValueError):
                inspect_bytes(altered)

    def test_truncated_rejected(self):
        with self.assertRaises(ValueError):
            inspect(IMAGE.read_bytes()[:-1])


if __name__ == '__main__':
    unittest.main()
