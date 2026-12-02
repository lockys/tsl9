import random
import unittest
import call_afc0 as c
import writer_af96 as w


class CallBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = c.BIN.read_bytes()
        cls.code = c.inspect(cls.data)
        cls.prefix = w.inspect(cls.data)

    def test_pin_truncation_and_each_instruction_bit(self):
        bad = bytearray(self.data); bad[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'identity'): c.inspect(bad)
        with self.assertRaisesRegex(ValueError, 'identity'): c.inspect(self.data[:-1])
        for ins in self.code:
            pc = ins[0]
            for length in range(4):
                with self.subTest(pc=pc, length=length), self.assertRaisesRegex(ValueError, 'truncated'):
                    c.decode(self.data[:pc - c.BASE + length])
            for bit in range(32):
                bad = bytearray(self.data); bad[pc - c.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(pc=pc, bit=bit), self.assertRaisesRegex(ValueError, 'unexpected'):
                    c.decode(bad)

    def test_registers_parameters_link_and_wrap(self):
        rng = random.Random(4160)
        for delta in (0, 1, 0xffff5040, 0xffff505c, 0xe0004100, 0xffffffff):
            for a2 in (0, 1, 2, 3, 4, 0xffffffff):
                r = [0] + [rng.getrandbits(32) for _ in range(31)]; r[12] = a2
                actual = c.run(self.code, r, delta)
                self.assertEqual(actual, c.oracle(r, delta))
                if delta == 0:
                    self.assertEqual([actual['registers'][i] for i in (10, 11, 12, 13, 14, 1)],
                                     [0x2000bee4, 0x2000bee3, int(a2 != 0), 0x99, 0xaaf2, 0xafc4])
                    self.assertEqual((actual['call_pc'], actual['pc']), (0xafc0, 0xab08))

    def check_prefix(self, result, byte, old):
        value = byte >> 4
        memory = {0x1003: byte, 0x2000bee7: old, 0x1234: 0xa5}
        trace = [('read', 0x1003, 1, byte), ('read', 0x2000bee7, 1, old)]
        if old == value:
            expected = {'memory': memory, 'trace': trace, 'pc': 0xaff6,
                        'a2': value, 'a5': old}
        else:
            memory[0x2000bee7] = value
            trace.append(('write', 0x2000bee7, 1, value))
            expected = {'memory': memory, 'trace': trace, 'pc': 0xafa0,
                        'a2': value & 3, 'a5': 0x2000bf96}
        self.assertEqual(result, expected)

    def test_branch_source_to_call(self):
        for byte in range(256):
            for old in range(256):
                memory = {0x1003: byte, 0x2000bee7: old, 0x1234: 0xa5}
                result = w.run(self.prefix, memory, 0x1000)
                self.check_prefix(result, byte, old)
                if old != byte >> 4:
                    r = [0] * 32; r[12] = result['a2']; r[15] = result['a5']; r[8] = 0x1000
                    actual = c.run(self.code, r)
                    expected = [0] * 32
                    expected[8] = 0x1000; expected[15] = 0x2000bf96
                    expected[12] = int((byte >> 4 & 3) != 0)
                    expected[10] = 0x2000bee4; expected[11] = 0x2000bee3
                    expected[13] = 0x99; expected[14] = 0xaaf2; expected[1] = 0xafc4
                    self.assertEqual(actual, {'registers': expected, 'pc': 0xab08, 'call_pc': 0xafc0})

    def test_missing_store_is_detected(self):
        # Replace only the decoded sb with an inert instruction, bypassing strict decode.
        broken = [(pc, 'auipc', 0, 0) if kind == 'sb' else ins
                  for ins in self.prefix for pc, kind in [ins[:2]]]
        result = w.run(broken, {0x1003: 0x20, 0x2000bee7: 0, 0x1234: 0xa5}, 0x1000)
        with self.assertRaises(AssertionError):
            self.check_prefix(result, 0x20, 0)
        with self.assertRaises(AssertionError):
            self.assertEqual(result['trace'], [('read', 0x1003, 1, 0x20),
                                               ('read', 0x2000bee7, 1, 0),
                                               ('write', 0x2000bee7, 1, 2)])

    def test_invalid_registers(self):
        for r in ([0] * 31, [1] + [0] * 31, [0] * 31 + [-1], [0] * 31 + [0x100000000]):
            with self.assertRaises(ValueError): c.run(self.code, r)


if __name__ == '__main__': unittest.main()
