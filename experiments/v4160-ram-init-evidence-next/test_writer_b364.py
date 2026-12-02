import hashlib
import unittest
from unittest.mock import patch
import writer_b364 as w


class WriterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = w.BIN.read_bytes()
        cls.code = w.inspect(cls.data)

    def test_identity_and_truncation(self):
        data = bytearray(self.data); data[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'identity'): w.inspect(data)
        with self.assertRaisesRegex(ValueError, 'identity'): w.inspect(self.data[:-1])
        for ins in self.code:
            with self.subTest(pc=ins[0]), self.assertRaisesRegex(ValueError, 'truncated'):
                w.decode(self.data[:ins[0] - w.BASE + 1])

    def test_all_instruction_bits_mutated(self):
        # Bypass only the whole-image pin; exercise semantic decoder on every bit.
        for index, ins in enumerate(self.code):
            end = self.code[index + 1][0] if index + 1 < len(self.code) else w.END
            for bit in range((end - ins[0]) * 8):
                data = bytearray(self.data)
                data[ins[0] - w.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(pc=hex(ins[0]), bit=bit):
                    with patch.object(w, 'SHA', hashlib.sha256(data).hexdigest()):
                        with self.assertRaisesRegex(ValueError, 'unexpected instruction'):
                            w.inspect(data)

    def compare(self, mem, a0, ra):
        original = dict(mem)
        actual = w.run(self.code, mem, a0, ra)
        self.assertEqual(actual, w.oracle(mem, a0, ra))
        self.assertEqual(mem, original)
        return actual

    def test_all_byte7(self):
        a0 = 0x1000
        for b7 in range(256):
            for b6, b8 in ((0, 0), (63, 254), (64, 1), (127, 255), (128, 2), (192, 3), (255, 255)):
                value = (b6 >> 6) | (b7 << 2) | ((b8 & 1) << 10)
                for old in (value, value ^ 1, 0xffff):
                    mem = {a0+6: b6, a0+7: b7, a0+8: b8,
                           w.DEST: old & 255, w.DEST+1: old >> 8}
                    result = self.compare(mem, a0, 0x1235)
                    self.assertEqual(result['pc'], 0x1234 if old == value else 0x13c4e)
                    self.assertEqual(result['ra'], 0x1235)

    def test_alias_and_wrap(self):
        for a0 in (w.DEST-8, w.DEST-7, w.DEST-6, w.DEST-5,
                   0xfffffff8, 0xfffffff9, 0xfffffffa, 0xffffffff):
            for seed in (0, 1, 127, 255):
                mem = {w.DEST: seed, w.DEST+1: seed ^ 0xff}
                for i in (6, 7, 8): mem[(a0+i) & w.MASK] = (seed + i*31) & 255
                result = self.compare(mem, a0, 0xffffffff)
                self.assertEqual([t[1] for t in result['trace'][:3]],
                                 [(a0+i) & w.MASK for i in (6, 7, 8)])
        for invalid in (-1, 0x100000000):
            for fn in (lambda: w.run(self.code, {}, invalid, 0),
                       lambda: w.oracle({}, 0, invalid)):
                with self.assertRaises(ValueError): fn()


if __name__ == '__main__': unittest.main()
