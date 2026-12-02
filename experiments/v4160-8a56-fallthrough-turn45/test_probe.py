import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import probe


class Tests(unittest.TestCase):
    def test_actual(self):
        r = probe.run()
        self.assertTrue(r['static_checks_passed'], r['error'])
        self.assertFalse(r['passed'])
        e = r['evidence']
        self.assertEqual(e['source_correspondence'], 'unknown')
        self.assertEqual([(x['pc'], x['raw']) for x in e['fallthrough']], [
            ('0x8a5e', '0111'), ('0x8a60', '22cc'), ('0x8a62', '26ca'),
            ('0x8a64', '4ac8'), ('0x8a66', '4ec6'), ('0x8a68', '06ce'),
            ('0x8a6a', '03d76109'), ('0x8a6e', '2a89'), ('0x8a70', '3684'),
            ('0x8a72', 'b284'), ('0x8a74', 'ae89'), ('0x8a76', '6310a702')])
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})

    def test_real_encoding_mutations(self):
        data, source = probe.BIN.read_bytes(), probe.SOURCE.read_bytes()
        # Bit mutations are applied to real encoded bytes, with explicit field oracles.
        cases = [(0x8a5e, 12, ('c.addi', 2, 2, 0, 2), True),
                 (0x8a60, 9, ('c.swsp', 8, 2, 28, 2), False),
                 (0x8a60, 2, ('c.swsp', 9, 2, 24, 2), False),
                 (0x8a6a, 31, ('lhu', 14, 3, -1898, 4), False),
                 (0x8a6e, 7, ('c.mv', 19, 10, 2), False),
                 (0x8a76, 8, ('bne', 14, 10, 34, 0x8a98, 4), False),
                 (0x8a5a, 20, ('bltu', 15, 12, 274, 0x8b6c, 4), False)]
        for pc, bit, expected, rejects in cases:
            with self.subTest(pc=hex(pc), bit=bit):
                changed = bytearray(data)
                changed[pc-probe.BASE+bit//8] ^= 1 << (bit % 8)
                if rejects:
                    with self.assertRaises(ValueError):
                        probe.decode(changed[pc-probe.BASE:pc-probe.BASE+4], pc)
                else:
                    self.assertEqual(probe.decode(changed[pc-probe.BASE:pc-probe.BASE+4], pc), expected)
                with self.assertRaises(ValueError):
                    probe.validate(changed, source)

    def test_branch_funct3_mutation(self):
        data, source = probe.BIN.read_bytes(), probe.SOURCE.read_bytes()
        pc = 0x8a76
        offset = pc - probe.BASE
        changed = bytearray(data)
        original = int.from_bytes(changed[offset:offset + 4], 'little')
        self.assertEqual(original, 0x02a71063)
        changed[offset + 1] ^= 0x10  # instruction bit 12: bne -> beq
        encoded = int.from_bytes(changed[offset:offset + 4], 'little')
        self.assertEqual(encoded, 0x02a70063)
        self.assertEqual(original ^ encoded, 1 << 12)
        self.assertEqual((original & 0x7f, (original >> 12) & 7), (0x63, 1))
        self.assertEqual((encoded & 0x7f, (encoded >> 12) & 7), (0x63, 0))
        with self.assertRaisesRegex(ValueError, '^unsupported 32-bit instruction$'):
            probe.decode(changed[offset:offset + 4], pc)
        # Validate the modified bytes directly, not through run()'s pre-pin check.
        with patch.object(probe, 'decode', wraps=probe.decode) as decode:
            with self.assertRaisesRegex(ValueError, '^unsupported 32-bit instruction$'):
                probe.validate(changed, source)
        self.assertEqual([call.args[1] for call in decode.call_args_list],
                         [0x8a5a] + [address for address, _ in probe.EXPECTED])
        self.assertEqual(bytes(decode.call_args.args[0]), bytes(changed[offset:offset + 4]))

    def test_error_and_post(self):
        with patch.object(probe, 'validate', side_effect=ValueError('injected')):
            r = probe.run()
        self.assertIn('injected', r['error'])
        self.assertIsNone(r['evidence'])
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})
        with patch.dict(probe.PINS, {probe.BIN: '0'*64}):
            r = probe.run()
        self.assertIn('pre pin', r['error'])
        self.assertIn('post pin', r['error'])
        self.assertIsNone(r['evidence'])
        self.assertIn('post', r['sha256'][str(probe.SOURCE)])

    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['unexpected']):
                p = subprocess.run([sys.executable, '-B'] + opt + [probe.__file__] + args,
                                   text=True, capture_output=True)
                self.assertEqual(p.returncode, 1)
                r = json.loads(p.stdout)
                self.assertIs(r['passed'], False)
                self.assertEqual(r['static_checks_passed'], not args)
                self.assertEqual(len(r['sha256']), 2)
                if args:
                    self.assertIsNone(r['evidence'])


if __name__ == '__main__':
    unittest.main()
