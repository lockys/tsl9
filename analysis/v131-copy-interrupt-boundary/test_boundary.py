"""Bounded static gates only; no target execution or reset-state assumptions."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
t = runpy.run_path(str(ROOT / 'analysis/v131-trap-path/check.py'))
r = t['reuse']
s = runpy.run_path(str(ROOT / 'analysis/resident-entry-reference-2026-10-21/source/inspect-source.py'))

class Boundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fw = t['FW'].read_bytes()
        cls.mem = t['source']['parse'](t['HEX'].read_bytes())
        cls.candidate = bytes(cls.mem[p] for p in range(0x40000, 0x6ea66))

    def test_pinned_and_csr_operands(self):
        t['gate'](self.fw, t['HEX'].read_bytes())
        self.assertEqual(r['csr'](self.fw, 0x8000, 0x1870c), (2, 0, 5, 0x300))
        self.assertEqual(r['addi'](self.fw, 0x8000, 0x18708), (5, 5, -1912))
        # CSRRS sets bits; old non-mask bits are not assumed zero.
        for old in (0, 0xffffffff, 0xa5004001):
            self.assertEqual((old | 0x1888) & ~0x1888, old & ~0x1888)

    def test_instruction_mutations_bypass_outer_hash(self):
        for address, mask in ((0x1870c, 0x10), (0x1871c, 0x10), (0x18730, 0x80)):
            f = bytearray(self.fw); f[address - 0x8000] ^= mask
            with self.subTest(pc=hex(address)), self.assertRaises((AssertionError, ValueError)):
                r['raw_gate'](f, self.candidate)
        for address, mask in ((0x40286, 4), (0x4028c, 0x80), (0x6de72, 0x10), (0x6de7a, 0x80), (0x402a8, 0x10)):
            c = bytearray(self.candidate); c[address - 0x40000] ^= mask
            with self.subTest(pc=hex(address)), self.assertRaises((AssertionError, ValueError)):
                s['gate'](c)

    def test_missing_word(self):
        self.assertTrue(all(p in self.mem for p in range(0x6eaa4, 0x6eb2c)))
        self.assertTrue(all(p not in self.mem for p in range(0x6eb2c, 0x6eb30)))

if __name__ == '__main__':
    unittest.main()
