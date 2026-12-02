import random
import unittest
import call_affc as c
import writer_af96 as w


class CallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = c.BIN.read_bytes(); cls.code = c.inspect(cls.data); cls.prefix = w.inspect(cls.data)

    def test_pins_and_mutations(self):
        bad = bytearray(self.data); bad[-1] ^= 1
        for data in (bad, self.data[:-1]):
            with self.assertRaisesRegex(ValueError, 'identity'): c.inspect(data)
        for pc, kind, *_ in self.code:
            size = 2 if kind == 'andi' else 4
            for length in range(size):
                with self.subTest(pc=pc, length=length), self.assertRaisesRegex(ValueError, 'truncated'):
                    c.decode(self.data[:pc - c.BASE + length])
            for bit in range(size * 8):
                bad = bytearray(self.data); bad[pc - c.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(pc=pc, bit=bit), self.assertRaisesRegex(ValueError, 'unexpected'):
                    c.decode(bad)

    def test_call_registers_and_wrap(self):
        rng = random.Random(4160)
        for s0 in (0, 0xfffffffc, 0xfffffffd, 0xffffffff):
            for byte in range(256):
                r = [0] + [rng.getrandbits(32) for _ in range(31)]; r[8] = s0
                mem = {(s0 + 4) & c.MASK: byte, 0x1234: 0xa5}
                for delta in (0, 0xffff5004, 0xffffffff):
                    self.assertEqual(c.run(self.code, mem, r, delta), c.oracle(mem, r, delta))
        for r in ([0] * 31, [1] + [0] * 31, [0] * 31 + [-1]):
            with self.assertRaises(ValueError): c.run(self.code, {}, r)
        with self.assertRaises(KeyError): c.run(self.code, {}, [0] * 32)
        with self.assertRaises(ValueError): c.run(self.code, {4: 256}, [0] * 32)

    def check_composition(self, memory, s0):
        original = dict(memory); src = (s0 + 3) & c.MASK; arg = (s0 + 4) & c.MASK
        byte, old = original[src], original[w.DEST]; value = byte >> 4
        expected_mem = dict(original)
        trace = [('read', src, 1, byte), ('read', w.DEST, 1, old)]
        prefix = w.run(self.prefix, memory, s0)
        if old != value:
            expected_mem[w.DEST] = value; trace.append(('write', w.DEST, 1, value))
            self.assertEqual(prefix, {'memory': expected_mem, 'trace': trace, 'pc': 0xafa0,
                                      'a2': value & 3, 'a5': 0x2000bf96})
        else:
            self.assertEqual(prefix, {'memory': expected_mem, 'trace': trace, 'pc': 0xaff6,
                                      'a2': value, 'a5': old})
            r = [0] * 32; r[8] = s0; r[12] = value; r[15] = old
            result = c.run(self.code, prefix['memory'], r)
            expected_r = list(r); expected_r[10] = expected_mem[arg] & 31; expected_r[1] = 0xb000
            trace.append(('read', arg, 1, expected_mem[arg]))
            self.assertEqual(result, {'registers': expected_r, 'memory': expected_mem,
                                      'trace': trace[2:], 'pc': 0xab7c, 'call_pc': 0xaffc})
            self.assertEqual(prefix['trace'] + result['trace'], trace)
        self.assertEqual(memory, original)

    def test_composition_all_source_and_old(self):
        for byte in range(256):
            for old in range(256):
                self.check_composition({0x1003: byte, 0x1004: 0xe7, w.DEST: old, 0x1234: 0xa5}, 0x1000)

    def test_alias_and_wrap(self):
        # Source aliases destination, then call argument aliases destination; both branches.
        for s0 in (w.DEST - 3, w.DEST - 4, 0xfffffffc, 0xfffffffd):
            src = (s0 + 3) & c.MASK; arg = (s0 + 4) & c.MASK
            for byte in (0, 1, 16, 0xf0, 0xff):
                for old in (0, 1, 15, 255):
                    mem = {src: byte, arg: 0xb7, w.DEST: old, 0x1234: 0xa5}
                    self.check_composition(mem, s0)


if __name__ == '__main__': unittest.main()
