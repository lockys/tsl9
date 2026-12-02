"""Offline byte evidence for the nonzero successor; never executes firmware."""
import hashlib
from pathlib import Path
import unittest

BASE = 0x8000
APP = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x11c64: bytes.fromhex('97a6ff1f83c6f63617a7ff1f1307c73563990650054797a6ff1fa38ce63417a7ff1f2325f73497a7ff1f2393073497a7ff1f23800734b7070400bc4f1306001e854517a5ff1f034525328297b7070400bc4f13060028894517a5ff1f0345c530829799a7'),
    0x12186: bytes.fromhex('5443e394f6b28347a70093f7f70fe39e07b08547014517a7ff1f230bf7e2eff02f9bb7070400fc4f854517a5ff1f034585e18297ddbc'),
}

def verify(data):
    for pc, expected in WINDOWS.items():
        if data[pc-BASE:pc-BASE+len(expected)] != expected:
            raise ValueError('window mismatch')

def branch(data, pc):
    w = int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    if w & 127 != 0x63:
        raise ValueError('not branch')
    n = ((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1
    return ((w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31, pc + (n - 8192 if n & 4096 else n))

def jal(data, pc):
    w = int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    if w & 127 != 0x6f:
        raise ValueError('not jal')
    n = ((w >> 31) & 1) << 20 | ((w >> 12) & 255) << 12 | ((w >> 20) & 1) << 11 | ((w >> 21) & 1023) << 1
    return ((w >> 7) & 31, pc + (n - (1 << 21) if n & (1 << 20) else n))

def cjump(data, pc):
    w = int.from_bytes(data[pc-BASE:pc-BASE+2], 'little')
    if w & 0xe003 != 0xa001:
        raise ValueError('not c.j')
    n = ((w >> 12) & 1) << 11 | ((w >> 11) & 1) << 4 | ((w >> 9) & 3) << 8 | ((w >> 8) & 1) << 10 | ((w >> 7) & 1) << 6 | ((w >> 6) & 1) << 7 | ((w >> 3) & 7) << 1 | ((w >> 2) & 1) << 5
    return pc + (n - 4096 if n & 2048 else n)

class NonzeroEvidence(unittest.TestCase):
    def test_bytes_and_integrity(self):
        data = APP.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), SHA)
        verify(data)
        for pc, expected in WINDOWS.items():
            for offset in (0, len(expected)//2, len(expected)-1):
                altered = bytearray(data); altered[pc-BASE+offset] ^= 1
                with self.assertRaises(ValueError): verify(altered)
            with self.assertRaises(ValueError): verify(data[:pc-BASE+len(expected)-1])

    def test_edges(self):
        data = APP.read_bytes()
        self.assertEqual(branch(data, 0x11c74), (1, 13, 0, 0x12186))
        self.assertEqual(branch(data, 0x12188), (1, 13, 15, 0x11cb0))
        self.assertEqual(branch(data, 0x12194), (1, 15, 0, 0x11cb0))
        self.assertEqual(jal(data, 0x121a4), (1, 0x11356))
        self.assertEqual(cjump(data, 0x121ba), 0x11cb0)
        self.assertEqual(cjump(data, 0x11cc6), 0x1240c)

if __name__ == '__main__': unittest.main()
