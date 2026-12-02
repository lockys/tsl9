"""Bounded static byte checks, not firmware execution."""
import hashlib
from pathlib import Path
import unittest

APP = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
WINDOW = bytes.fromhex('9147631cfa7e03c709009307f00f6316f77e03c7190089476311f77e03c7290093070004631bf77c03c7390085476316f77c8347290003471900a2074207ba9703473900ba97034709006207ba976386077a')

def verify_window(data):
    if data[0x11c12-BASE:0x11c64-BASE] != WINDOW:
        raise ValueError('window mismatch')

def branch(word, pc):
    if word & 0x7f != 0x63:
        raise ValueError('not branch')
    imm = ((word >> 31) & 1) << 12 | ((word >> 7) & 1) << 11 | ((word >> 25) & 63) << 5 | ((word >> 8) & 15) << 1
    if imm & 0x1000: imm -= 0x2000
    return ((word >> 12) & 7, (word >> 15) & 31, (word >> 20) & 31, pc + imm)

def lbu(word):
    if word & 0x707f != 0x4003: raise ValueError('not lbu')
    imm = word >> 20
    if imm & 0x800: imm -= 0x1000
    return ((word >> 7) & 31, (word >> 15) & 31, imm)

class Evidence(unittest.TestCase):
    def test_image_and_window(self):
        data = APP.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), SHA)
        verify_window(data)
        for offset in (0, 2, len(WINDOW)-1):
            changed = bytearray(data); changed[0x11c12-BASE+offset] ^= 1
            with self.assertRaises(ValueError): verify_window(changed)
        with self.assertRaises(ValueError): verify_window(data[:0x11c63-BASE])

    def test_guard_branch_targets(self):
        data = APP.read_bytes()
        for pc in (0x11c14, 0x11c20, 0x11c2a, 0x11c36, 0x11c40):
            word = int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
            f, rs1, rs2, target = branch(word, pc)
            self.assertEqual((f, rs2, target), (1, 15, 0x1240c))
            self.assertEqual(rs1, 20 if pc == 0x11c14 else 14)
        f, rs1, rs2, target = branch(int.from_bytes(data[0x11c60-BASE:0x11c64-BASE], 'little'), 0x11c60)
        self.assertEqual((f, rs1, rs2, target), (0, 15, 0, 0x1240c))

    def test_decoder_negative_controls(self):
        with self.assertRaises(ValueError): branch(0x00000013, 0x1000)
        with self.assertRaises(ValueError): lbu(0x00000013)
        # lbu x14,-1(x19) uses a signed 12-bit offset.
        self.assertEqual(lbu(0xfff9c703), (14, 19, -1))
        # beq x0,x0,-4 exercises sign extension independently of the image.
        self.assertEqual(branch(0xfe000ee3, 0x1000), (0, 0, 0, 0xffc))

    def test_loads(self):
        data = APP.read_bytes()
        for pc, rd, rs, off in [(0x11c18,14,19,0),(0x11c24,14,19,1),(0x11c2e,14,19,2),(0x11c3a,14,19,3),(0x11c44,15,18,2),(0x11c48,14,18,1),(0x11c52,14,18,3),(0x11c58,14,18,0)]:
            with self.subTest(pc=hex(pc)):
                self.assertEqual(lbu(int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')), (rd,rs,off))

if __name__ == '__main__': unittest.main()
