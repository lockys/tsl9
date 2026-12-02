import unittest
from unittest.mock import patch
import outer_to_leaf_composition as c


class Composition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = c.outer.image()

    def state(self, byte=4):
        r = [0] * 32
        r[1], r[2], r[8], r[10] = 0x7770, 0x4000, 0x1234, 0x5000
        m = {a: 0 for a in range(0x3fe0, 0x4000)}
        m.update({0x5000: 0x1c, 0x5001: 2, 0x5002: 99, 0x5003: byte, 0x2000bfb5: 3})
        return r, m

    def test_all_bytes(self):
        for byte in range(256):
            r, m = self.state(byte)
            execute = c.caller.leaf.execute

            def intercept(code, ptr, memory):
                self.assertIs(memory, m, 'leaf must receive outer shared RAM')
                self.assertEqual(ptr, 0x5000)
                for address, value in ((0x3fe8, 0x5000), (0x3fec, 0x1095a),
                                       (0x3ff8, 0x1234), (0x3ffc, 0x7770)):
                    self.assertEqual(bytes(memory[address + i] for i in range(4)),
                                     value.to_bytes(4, 'little'))
                return execute(code, ptr, memory)

            with patch.object(c.caller.leaf, 'execute', side_effect=intercept) as leaf:
                out = c.run(self.raw, r, m)
                self.assertEqual(leaf.call_count, 1)
            self.assertEqual(out['result'], int(byte == 4))
            self.assertEqual(out['branch'], 0x1084c if byte == 4 else 0x10866)
            self.assertEqual(out['registers'][1], 0x10848)
            self.assertIs(out['memory'], m)
            self.assertIn(0x14d34, [pc for pc, _ in out['outer_trace']])

    def test_missing_alias_and_bounds(self):
        r, m = self.state(); del m[0x5003]
        with self.assertRaisesRegex(ValueError, 'unmapped'): c.run(self.raw, r, m)
        r, m = self.state(); r[10] = 0x3ff8
        with self.assertRaisesRegex(ValueError, 'alias'): c.run(self.raw, r, m)
        r, m = self.state(); r[10] = 0xfffffffe
        with self.assertRaisesRegex(ValueError, 'bounds'): c.run(self.raw, r, m)
        r, m = self.state(); r[2] = 8
        with self.assertRaisesRegex(ValueError, 'bounds'): c.run(self.raw, r, m)
        r, m = self.state(); m[0x8000] = 0
        with self.assertRaisesRegex(ValueError, 'overlaps ROM'): c.run(self.raw, r, m)

    def test_wrong_paths_and_mutations(self):
        for addr, val in ((0x2000bfb5, 4), (0x5000, 0xa9)):
            r, m = self.state(); m[addr] = val
            with self.assertRaises(ValueError): c.run(self.raw, r, m)
        for pc in (0x14d34, 0x1a6c4, 0x10948, 0x10956, 0x10840, 0x10846, 0x105c4):
            bad = bytearray(self.raw); bad[pc - 0x8000] ^= 1
            r, m = self.state()
            with self.subTest(pc=hex(pc)), self.assertRaisesRegex(ValueError, 'image identity'):
                c.run(bad, r, m)

    def test_window_guards_independently(self):
        for pc, expected in ((0x10944, c.PREFIX), (0x1083c, c.CALLER), (0x105c4, c.LEAF)):
            bad = bytearray(self.raw); bad[pc - 0x8000] ^= 1
            with self.assertRaisesRegex(ValueError, 'window identity'):
                c.window(bad, pc, expected)


if __name__ == '__main__':
    unittest.main()
