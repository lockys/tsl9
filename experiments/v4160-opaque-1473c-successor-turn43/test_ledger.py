import contextlib
import io
import json
import sys
import unittest
from unittest import mock

import ledger


class EncodeCJTests(unittest.TestCase):
    def test_single_immediate_bits(self):
        # Fixed C.J encodings: each offset has exactly one 12-bit immediate bit set.
        cases = [(2, 0xa009), (4, 0xa011), (8, 0xa021),
                 (16, 0xa801), (32, 0xa005), (64, 0xa081),
                 (128, 0xa041), (256, 0xa201), (512, 0xa401),
                 (1024, 0xa101), (-2048, 0xb001)]
        for offset, raw in cases:
            with self.subTest(offset=offset):
                self.assertEqual(ledger.encode_cj(offset), raw)

    def test_invalid_alignment_and_range(self):
        for offset in (-2050, -2049, -1, 1, 2047, 2048):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                ledger.encode_cj(offset)


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = ledger.BIN.read_bytes()
        cls.source = ledger.SOURCE.read_bytes()

    def test_actual(self):
        r = ledger.survey(self.binary, self.source)
        self.assertEqual(r['successor'], {'pc': 0x1473c, 'raw': 'bab1', 'offset': -1700, 'target': 0x14098})
        self.assertEqual(r['call']['target'], 0x8a56)
        self.assertEqual(r['call']['link'], 0x1473c)

    def test_cj_bit_mutations(self):
        # Literal mapping is independent of the production decoder's table.
        deltas = {2: 32, 3: 2, 4: 4, 5: 8, 6: 128, 7: 64,
                  8: 1024, 9: 256, 10: 512, 11: 16, 12: -2048}
        raw = 0xbab1
        for bit in range(16):
            changed = raw ^ (1 << bit)
            with self.subTest(bit=bit):
                if bit in deltas:
                    base_unsigned = (-1700) & 0xfff
                    expected_unsigned = base_unsigned ^ (1 << (abs(deltas[bit]).bit_length() - 1))
                    expected = expected_unsigned - 4096 if expected_unsigned & 2048 else expected_unsigned
                    self.assertEqual(ledger.decode_cj(changed, 0x1473c), (expected, (0x1473c + expected) & 0xffffffff))
                else:
                    with self.assertRaises(ValueError):
                        ledger.decode_cj(changed, 0x1473c)
                b = bytearray(self.binary)
                b[0x1473c-ledger.BASE:0x1473e-ledger.BASE] = changed.to_bytes(2, 'little')
                with self.assertRaises(ValueError):
                    ledger.survey(b, self.source)

    def test_jal_every_bit(self):
        # Every immediate, opcode and rd bit must be rejected by the raw guard.
        for bit in range(32):
            with self.subTest(bit=bit):
                b = bytearray(self.binary)
                b[0x14738-ledger.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    ledger.survey(b, self.source)
                word = 0xb1ef40ef ^ (1 << bit)
                if bit < 7:
                    with self.assertRaises(ValueError):
                        ledger.jal(word, 0x14738)
                else:
                    self.assertNotEqual(ledger.jal(word, 0x14738), (1, -48354, 0x8a56, 0x1473c))

    def test_source_mutations(self):
        for old, new in [(b'jal ra, tsl9_dispatch23_filter_8a56', b'jal ra, other'),
                         (b'c.j .Ldispatch23-0x682', b'c.j .Ldispatch23-0x680'),
                         (b'.option rvc', b'.option norvc'),
                         (b'c.mv a0, s1', b'c.mv a0, s2')]:
            with self.subTest(old=old):
                self.assertIn(old, self.source)
                with self.assertRaises(ValueError):
                    ledger.survey(self.binary, self.source.replace(old, new, 1))
        with self.assertRaises(ValueError):
            ledger.survey(self.binary, self.source + ledger.BLOCK.encode())

    def test_synthetic(self):
        for offset, raw in [(-2048, 0xb001), (-2, 0xbffd), (0, 0xa001), (2, 0xa009), (2046, 0xaffd)]:
            with self.subTest(offset=offset):
                self.assertEqual(ledger.encode_cj(offset), raw)
                self.assertEqual(ledger.decode_cj(raw, 0), (offset, offset & 0xffffffff))
        self.assertEqual(ledger.decode_cj(0xbffd, 0), (-2, 0xfffffffe))
        self.assertEqual(ledger.decode_cj(0xa009, 0xfffffffe), (2, 0))
        for offset in (-2050, 2048, 1):
            with self.assertRaises(ValueError):
                ledger.encode_cj(offset)

    def test_cli_paths(self):
        for args, bad_pre, bad_after in [([], False, False), (['--unknown'], False, False),
                                         ([], True, False), ([], False, True)]:
            actual = ledger.pins()
            bad = (actual[0], {k: dict(v, matches=False) for k, v in actual[1].items()})
            with self.subTest(args=args, pre=bad_pre, after=bad_after), \
                    mock.patch.object(sys, 'argv', ['ledger.py'] + args), \
                    mock.patch.object(ledger, 'pins', side_effect=[bad if bad_pre else actual, bad if bad_after else actual]), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(ledger.main(), 1)
                result = json.loads(output.getvalue())
                self.assertFalse(result['passed'])
                self.assertEqual(result['bounded_passed'], not (args or bad_pre or bad_after))
                self.assertEqual(set(result['hashes']), {'before', 'after'})


if __name__ == '__main__':
    unittest.main()
