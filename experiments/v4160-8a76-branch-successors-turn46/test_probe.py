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
        self.assertEqual(e['reachability'], 'unknown')
        self.assertEqual(e['gp_and_stack_effects'], 'unknown')
        for key, (pc, raw, fields) in zip(('branch', 'if_x14_equals_x10_fallthrough',
                                           'if_x14_differs_from_x10_taken'), probe.EXPECTED):
            self.assertEqual(e[key], {'pc': hex(pc), 'raw': raw, 'fields': fields})
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})

    def test_every_branch_bit(self):
        data, source = probe.BIN.read_bytes(), probe.SOURCE.read_bytes()
        pc, off = 0x8a76, 0x8a76 - probe.BASE
        self.assertEqual(data[off:off+4].hex(), '6310a702')
        # Explicit independent B-immediate bit weights; bit 25 was originally set.
        weights = {7: 2048, 8: 2, 9: 4, 10: 8, 11: 16, 25: -32,
                   26: 64, 27: 128, 28: 256, 29: 512, 30: 1024, 31: -4096}
        for bit in range(32):
            with self.subTest(bit=bit):
                changed = bytearray(data)
                changed[off + bit // 8] ^= 1 << (bit % 8)
                raw = changed[off:off+4]
                if bit in weights:
                    imm = 32 + weights[bit]
                    expected = ('bne', 14, 10, imm, pc + imm, 4)
                elif 15 <= bit <= 19:
                    expected = ('bne', 14 ^ (1 << (bit-15)), 10, 32, 0x8a96, 4)
                elif 20 <= bit <= 24:
                    expected = ('bne', 14, 10 ^ (1 << (bit-20)), 32, 0x8a96, 4)
                elif bit == 12:
                    expected = ('beq', 14, 10, 32, 0x8a96, 4)
                elif bit == 14:
                    expected = ('bge', 14, 10, 32, 0x8a96, 4)
                else:
                    expected = None
                if expected is None:
                    with self.assertRaises(ValueError):
                        probe.decode(raw, pc)
                else:
                    self.assertEqual(probe.decode(raw, pc), expected)
                with self.assertRaises(ValueError):
                    probe.validate(changed, source)

    def test_successor_mutations_and_truncation(self):
        data, source = probe.BIN.read_bytes(), probe.SOURCE.read_bytes()
        for pc in (0x8a7a, 0x8a96):
            changed = bytearray(data)
            changed[pc-probe.BASE] ^= 4
            with self.assertRaises(ValueError):
                probe.validate(changed, source)
        for raw in (b'', b'\x63\x10'):
            with self.assertRaises(ValueError):
                probe.decode(raw, 0x8a76)

    def test_failures_still_check_both_pins(self):
        with patch.object(probe, 'validate', side_effect=ValueError('injected')):
            r = probe.run()
        self.assertIn('injected', r['error'])
        self.assertIsNone(r['evidence'])
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})
        for path in probe.PINS:
            with self.subTest(path=path), patch.dict(probe.PINS, {path: '0'*64}):
                r = probe.run()
                self.assertIn('pre pin', r['error'])
                self.assertIn('post pin', r['error'])
                self.assertIsNone(r['evidence'])
                self.assertEqual(len(r['sha256']), 2)
                self.assertTrue(all('post' in v for v in r['sha256'].values()))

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
