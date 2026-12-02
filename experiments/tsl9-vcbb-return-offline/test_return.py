"""Static byte and control-transfer checks only; does not execute the image."""
import hashlib
from pathlib import Path
import unittest

BASE = 0x8000
IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOW = bytes.fromhex('b707040083a7c71283454400130584008297b7070400bc5722858297a167a58fb250225492540259f249624ad24a424bb24b224c924c024d3e8545618280')

def verify(data):
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('image hash mismatch')
    if data[0x1240c-BASE:0x1244a-BASE] != WINDOW:
        raise ValueError('window mismatch')

def cr_control(raw):
    if len(raw) != 2:
        raise ValueError('truncated')
    w = int.from_bytes(raw, 'little')
    # CR: quadrant 2, funct3 100, rs2 zero, rs1 nonzero.
    if w & 0xe07f != 0x8002 or not ((w >> 7) & 31):
        raise ValueError('not c.jr/c.jalr')
    return ('jalr' if w & 0x1000 else 'jr', (w >> 7) & 31)

def cj_target(raw, pc):
    if len(raw) != 2:
        raise ValueError('truncated')
    w = int.from_bytes(raw, 'little')
    if w & 0xe003 != 0xa001:
        raise ValueError('not c.j')
    n = ((w >> 12) & 1) << 11 | ((w >> 11) & 1) << 4 | ((w >> 9) & 3) << 8 | ((w >> 8) & 1) << 10 | ((w >> 7) & 1) << 6 | ((w >> 6) & 1) << 7 | ((w >> 3) & 7) << 1 | ((w >> 2) & 1) << 5
    return pc + (n - 4096 if n & 2048 else n)

class StaticEvidence(unittest.TestCase):
    def test_image_and_negative_integrity(self):
        data = IMAGE.read_bytes()
        verify(data)
        for off in (0, 0x1240c-BASE, 0x1241c-BASE, 0x12448-BASE, len(data)-1):
            mutated = bytearray(data); mutated[off] ^= 1
            with self.assertRaises(ValueError): verify(mutated)
        with self.assertRaises(ValueError): verify(data[:0x12449-BASE])

    def test_control_flow(self):
        data = IMAGE.read_bytes(); verify(data)
        get = lambda pc: data[pc-BASE:pc-BASE+2]
        self.assertEqual(cj_target(get(0x11cc6), 0x11cc6), 0x1240c)
        self.assertEqual(cr_control(get(0x1241c)), ('jalr', 15))
        self.assertEqual(cr_control(get(0x12426)), ('jalr', 15))
        self.assertEqual(cr_control(get(0x12448)), ('jr', 1))
        for invalid in (b'', b'\x82', bytes.fromhex('0290'), bytes.fromhex('8697'), bytes.fromhex('0100')):
            with self.assertRaises(ValueError): cr_control(invalid)
        with self.assertRaises(ValueError): cj_target(bytes.fromhex('8297'), 0x11cc6)
        self.assertNotEqual(cj_target(bytes.fromhex('9da7'), 0x11cc6), 0x1240c)

if __name__ == '__main__': unittest.main()
