import unittest
import writer_af96 as w


class WriterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = w.BIN.read_bytes()
        cls.code = w.inspect(cls.data)

    def test_pin_and_truncation(self):
        data = bytearray(self.data); data[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'identity'): w.inspect(data)
        with self.assertRaisesRegex(ValueError, 'identity'): w.inspect(self.data[:-1])
        for ins in self.code:
            with self.subTest(pc=ins[0]), self.assertRaisesRegex(ValueError, 'truncated'):
                w.decode(self.data[:ins[0] - w.BASE + 1])

    def test_each_instruction_bit_direct_decoder(self):
        for i, ins in enumerate(self.code):
            end = self.code[i + 1][0] if i + 1 < len(self.code) else w.END
            for bit in range((end - ins[0]) * 8):
                data = bytearray(self.data)
                data[ins[0] - w.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(pc=hex(ins[0]), bit=bit), self.assertRaisesRegex(ValueError, 'unexpected instruction'):
                    w.decode(data)

    def compare(self, mem, s0):
        original = dict(mem)
        actual = w.run(self.code, mem, s0)
        self.assertEqual(actual, w.oracle(mem, s0))
        self.assertEqual(mem, original)
        return actual

    def test_all_input_and_old_values(self):
        for byte in range(256):
            for old in range(256):
                result = self.compare({0x1003: byte, w.DEST: old}, 0x1000)
                equal = byte >> 4 == old
                self.assertEqual(result['pc'], 0xaff6 if equal else 0xafa0)
                self.assertEqual(result['a2'], byte >> 4 if equal else (byte >> 4) & 3)
                self.assertEqual(len(result['trace']), 2 if equal else 3)

    def test_invalid_read_bytes(self):
        for bad in (-1, 256, 1.5, '1', None):
            for address in (0x1003, w.DEST):
                mem = {0x1003: 16, w.DEST: 0}
                mem[address] = bad
                for fn in (lambda: w.run(self.code, mem, 0x1000),
                           lambda: w.oracle(mem, 0x1000)):
                    with self.subTest(bad=bad, address=address), self.assertRaisesRegex(ValueError, 'byte range'):
                        fn()
        # Unread locations do not affect this local slice.
        self.compare({0x1003: 16, w.DEST: 0, 0x9999: 256}, 0x1000)

    def test_alias_wrap_and_invalid(self):
        for s0 in (w.DEST - 3, w.DEST - 4, w.DEST - 2, 0xfffffffd, 0xfffffffe, 0xffffffff):
            for byte in range(256):
                mem = {w.DEST: byte ^ 0xff, (s0 + 3) & w.MASK: byte}
                result = self.compare(mem, s0)
                self.assertEqual([t[1] for t in result['trace'][:2]], [(s0 + 3) & w.MASK, w.DEST])
        for s0 in (-1, 0x100000000):
            for fn in (lambda: w.run(self.code, {}, s0), lambda: w.oracle({}, s0)):
                with self.assertRaises(ValueError): fn()


if __name__ == '__main__': unittest.main()
