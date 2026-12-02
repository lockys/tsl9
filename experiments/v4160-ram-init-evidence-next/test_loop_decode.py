import unittest
from unittest.mock import patch
import hashlib
import loop_decode as ld


class LoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ld.BIN.read_bytes()

    def test_results(self):
        r, t = ld.inspect(self.data)
        self.assertEqual((r['copy_start'], r['copy_end'], r['zero_start'], r['zero_end']),
                         (0x20004000, 0x20004080, 0x20004080, 0x2000c958))
        for key, n, first, last in [('copy_source', 32, 0x1ab60, 0x1abdc),
                                    ('copy_dest', 32, 0x20004000, 0x2000407c),
                                    ('zero_dest', 8758, 0x20004080, 0x2000c954)]:
            self.assertEqual((len(t[key]), t[key][0], t[key][-1]), (n, first, last))

    def test_pin(self):
        d = bytearray(self.data); d[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'identity'):
            ld.inspect(d)
        with self.assertRaisesRegex(ValueError, 'identity'):
            ld.inspect(self.data[:-1])

    def test_mutations_reach_decoder(self):
        # Each branch: condition, rs1, rs2, target; both stores, load,
        # every increment and setup operand. Patch only identity, never witnesses.
        cases = [(pc, bit) for pc in (0x186ca, 0x186da, 0x186ea, 0x186f4)
                 for bit in (12, 15, 20, 8)]
        cases += [(pc, bit) for pc in (0x186ce, 0x186d2, 0x186ee)
                  for bit in (0, 12, 15, 20, 7)]
        cases += [(pc, bit) for pc in (0x186d6, 0x186d8, 0x186f2)
                  for bit in (0, 2, 7)]
        cases += [(pc, bit) for pc in (0x186c2, 0x186c6, 0x186de)
                  for bit in (0, 7, 15, 20)]
        cases += [(pc, bit) for pc in (0x186aa, 0x186ba, 0x186e2)
                  for bit in (0, 12, 32, 39, 52)]
        for pc, bit in cases:
            with self.subTest(pc=hex(pc), bit=bit):
                d = bytearray(self.data); d[pc - ld.BASE + bit // 8] ^= 1 << (bit % 8)
                with patch.object(ld, 'SHA', hashlib.sha256(d).hexdigest()):
                    with self.assertRaises(ValueError) as cm:
                        ld.inspect(d)
                    self.assertNotIn('identity', str(cm.exception))

    def test_sp_pair_each_bit_and_control_flow(self):
        # All bits of both instructions, including destination/source registers,
        # opcodes and immediates, must be checked independently of the pin.
        for bit in range(64):
            with self.subTest(bit=bit):
                d = bytearray(self.data)
                d[0x186b2 - ld.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    ld.decode(d)
        for pc, word in ((0x186b2, 0x0000006f),  # JAL x0,0
                         (0x186b6, 0x000101e7)):  # JALR gp,0(sp)
            with self.subTest(pc=hex(pc)):
                d = bytearray(self.data)
                d[pc - ld.BASE:pc - ld.BASE + 4] = word.to_bytes(4, 'little')
                with self.assertRaises(ValueError):
                    ld.decode(d)

    def test_truncation_direct_decoder(self):
        for end in (0x186aa, 0x186b3, 0x186b7, 0x186b9, 0x186c3, 0x186cd, 0x186d7, 0x186f7):
            with self.subTest(end=hex(end)), self.assertRaisesRegex(ValueError, 'truncated'):
                ld.decode(self.data[:end - ld.BASE])

    def test_model_bounds_and_wrap(self):
        r = ld.decode(self.data)
        for address in (0, 0xfffffffc):
            with self.subTest(empty=address):
                self.assertEqual(ld.model(dict(r, zero_start=address, zero_end=address))['zero_dest'], [])
        for address in (-4, 0x100000000, 0x100000004):
            for changes in ({'zero_start': address, 'zero_end': address},
                            {'zero_start': address, 'zero_end': r['zero_end']},
                            {'zero_start': 0, 'zero_end': address}):
                with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, '32-bit'):
                    ld.model(dict(r, **changes))
        for changes in ({'zero_end': 0x100000000},
                        {'zero_start': 0xfffffffc, 'zero_end': 0x100000000},
                        {'zero_start': 0, 'zero_end': 40004},
                        {'copy_step': 8}, {'zero_end': r['zero_end'] - 1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                ld.model(dict(r, **changes))
        with self.assertRaisesRegex(ValueError, 'wrap'):
            ld.add(0xfffffffc, 4)


if __name__ == '__main__':
    unittest.main()
