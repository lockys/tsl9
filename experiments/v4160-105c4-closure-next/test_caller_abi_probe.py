#!/usr/bin/env python3
import unittest
import caller_abi_probe as p


class CallerProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = p.image()
        cls.host = p.host_results()

    def test_original(self):
        p.probe(self.raw, self.host)

    def test_real_decodable_mutations(self):
        # c.mv a0,a2 instead of a1; c.mv a0,a5 instead of a4;
        # c.beqz a1 instead of a0 (both call paths).
        for pc, replacement in ((0x10840, '3285'), (0x107cc, '3e85'),
                                (0x1084a, '91cd'), (0x107d8, '85cd')):
            with self.subTest(pc=hex(pc)):
                raw = bytearray(self.raw)
                raw[pc-0x8000:pc-0x8000+2] = bytes.fromhex(replacement)
                with self.assertRaisesRegex(ValueError, 'call contract|branch mismatch'):
                    p.probe(raw, self.host)

    def test_unknown_is_not_skipped(self):
        raw = bytearray(self.raw)
        raw[0x1083c-0x8000:0x1083e-0x8000] = b'\x00\x00'
        with self.assertRaisesRegex(ValueError, 'unsupported instruction'):
            p.probe(raw, self.host)


if __name__ == '__main__':
    unittest.main()
