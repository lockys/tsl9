import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import probe


class Tests(unittest.TestCase):
    def test_fixed_records(self):
        r = probe.run()
        self.assertFalse(r['passed'])
        self.assertTrue(r['static_checks_passed'], r['error'])
        self.assertEqual(r['sha256'][str(probe.BIN)], {'pre': probe.PIN, 'post': probe.PIN})
        self.assertEqual(r['evidence'], {'pc': 0x8a7e, 'raw': '630cf700',
            'branch': {'op': 'beq', 'rs1': 14, 'rs2': 15, 'imm': 24, 'target': 0x8a96, 'fallthrough': 0x8a82},
            'successors': [{'edge': 'taken', 'pc': 0x8a96, 'raw': '83d7a109', 'length': 4},
                           {'edge': 'fallthrough', 'pc': 0x8a82, 'raw': 'b7070400', 'length': 4}],
            'source_correspondence': 'unknown', 'reachability': 'unknown',
            'condition': 'taken if x14 equals x15; otherwise fallthrough', 'execution': False})

    def test_bit_mutations(self):
        data = probe.BIN.read_bytes()
        original = 0x00f70c63
        weights = {7: 2048, 8: 2, 9: 4, 10: 8, 11: 16, 25: 32, 26: 64,
                   27: 128, 28: 256, 29: 512, 30: 1024, 31: -4096}
        for bit in list(weights) + list(range(12, 25)):
            word = original ^ (1 << bit)
            expected = {'op': 'beq', 'rs1': 14, 'rs2': 15, 'imm': 24,
                        'target': 0x8a96, 'fallthrough': 0x8a82}
            if bit in weights:
                expected['imm'] += weights[bit] * (-1 if original & (1 << bit) else 1)
                expected['target'] = 0x8a7e + expected['imm']
            elif bit < 15:
                expected['op'] = {12: 'bne', 14: 'blt'}.get(bit)
            elif bit < 20:
                expected['rs1'] ^= 1 << (bit - 15)
            else:
                expected['rs2'] ^= 1 << (bit - 20)
            raw = word.to_bytes(4, 'little')
            with self.subTest(bit=bit):
                if expected['op'] is None:
                    with self.assertRaises(ValueError):
                        probe.branch(raw, 0x8a7e)
                else:
                    self.assertEqual(probe.branch(raw, 0x8a7e), expected)
                altered = bytearray(data)
                altered[0xa7e:0xa82] = raw
                with self.assertRaises(ValueError):
                    probe.validate(altered)
        for bit in range(7):
            with self.subTest(opcode_bit=bit), self.assertRaises(ValueError):
                probe.branch((original ^ (1 << bit)).to_bytes(4, 'little'), 0x8a7e)
        for pc in (0x8a82, 0x8a96):
            for bit in range(32):
                altered = bytearray(data)
                altered[pc - probe.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(pc=pc, bit=bit), self.assertRaises(ValueError):
                    probe.validate(altered)

    def test_all_branch_operations(self):
        for f, op in ((0, 'beq'), (1, 'bne'), (4, 'blt'), (5, 'bge'), (6, 'bltu'), (7, 'bgeu')):
            w = (0x00f70c63 & ~(7 << 12)) | f << 12
            self.assertEqual(probe.branch(w.to_bytes(4, 'little'), 0x8a7e),
                {'op': op, 'rs1': 14, 'rs2': 15, 'imm': 24, 'target': 0x8a96, 'fallthrough': 0x8a82})
        for f in (2, 3):
            with self.assertRaises(ValueError):
                probe.branch(((0x00f70c63 & ~(7 << 12)) | f << 12).to_bytes(4, 'little'), 0x8a7e)

    def test_bounds(self):
        for data, pc in ((b'', 0x8000), (b'\x63\x00', 0x8000), (b'\x01\x00', 0x7ffe),
                         (b'\x01\x00', 0x8001), (b'\x1f\x00', 0x8000)):
            with self.subTest(data=data, pc=pc), self.assertRaises(ValueError):
                probe.instruction(data, pc)
        self.assertEqual(probe.instruction(b'\x01\x00', 0x8000), b'\x01\x00')
        with self.assertRaises(ValueError):
            probe.validate(probe.BIN.read_bytes()[:-1])

    def test_failure_snapshots(self):
        for kwargs in ({'args': ['bad']}, {}):
            with patch.object(probe, 'validate', side_effect=ValueError('injected')):
                r = probe.run(**kwargs)
            self.assertFalse(r['static_checks_passed'])
            self.assertIsNone(r['evidence'])
            self.assertEqual(r['sha256'][str(probe.BIN)], {'pre': probe.PIN, 'post': probe.PIN})
        with patch.object(probe, 'PIN', '0' * 64):
            r = probe.run()
        self.assertIn('pre pin', r['error'])
        self.assertIn('post pin', r['error'])
        self.assertEqual(r['sha256'][str(probe.BIN)], {'pre': probe.PIN, 'post': probe.PIN})

    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['--unknown']):
                p = subprocess.run([sys.executable, '-B'] + opt + [probe.__file__] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 1)
                r = json.loads(p.stdout)
                self.assertIs(r['passed'], False)
                self.assertEqual(r['static_checks_passed'], not args)
                self.assertEqual(r['sha256'][str(probe.BIN)], {'pre': probe.PIN, 'post': probe.PIN})


if __name__ == '__main__':
    unittest.main()
