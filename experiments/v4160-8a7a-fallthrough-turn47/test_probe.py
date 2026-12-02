import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import probe


class Tests(unittest.TestCase):
    def test_actual(self):
        r = probe.run()
        self.assertFalse(r['passed'])
        self.assertTrue(r['static_checks_passed'], r['error'])
        self.assertEqual(r['evidence']['source_correspondence'], 'unknown')
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})
        rows = [r['evidence']['branch']] + r['evidence']['fallthrough']
        self.assertEqual(rows, [{'pc': hex(pc), 'raw': raw, 'fields': fields}
                                for pc, raw, fields in probe.EXPECTED])

    def test_branch_semantic_bits(self):
        weights = {7: 2048, 8: 2, 9: 4, 10: 8, 11: 16, 25: 32,
                   26: 64, 27: 128, 28: 256, 29: 512, 30: 1024, 31: -4096}
        data, source = probe.BIN.read_bytes(), probe.SOURCE.read_bytes()
        for pc, imm0, name, r1, r2 in ((0x8a76, 32, 'bne', 14, 10),
                                       (0x8a7e, 24, 'beq', 14, 15)):
            off = pc - probe.BASE
            original = int.from_bytes(data[off:off+4], 'little')
            for bit in list(weights) + list(range(15, 25)):
                word = original ^ (1 << bit)
                if bit in weights:
                    delta = weights[bit] * (-1 if original & (1 << bit) else 1)
                    imm = imm0 + delta
                    expected = (name, r1, r2, imm, pc + imm, 4)
                elif bit < 20:
                    expected = (name, r1 ^ (1 << (bit-15)), r2, imm0, pc+imm0, 4)
                else:
                    expected = (name, r1, r2 ^ (1 << (bit-20)), imm0, pc+imm0, 4)
                with self.subTest(pc=pc, bit=bit):
                    raw = word.to_bytes(4, 'little')
                    self.assertEqual(probe.decode(raw, pc), expected)
                    changed = bytearray(data)
                    changed[off:off+4] = raw
                    with self.assertRaises(ValueError):
                        probe.validate(changed, source)

    def test_compressed_semantic_bits(self):
        data, source = probe.BIN.read_bytes(), probe.SOURCE.read_bytes()
        for pc, name, imm0 in ((0x8a7a, 'c.lui', 16), (0x8a7c, 'c.addi', -2)):
            off = pc-probe.BASE
            h = int.from_bytes(data[off:off+2], 'little')
            for bit in list(range(2, 7)) + list(range(7, 12)) + [12]:
                changed_h = h ^ (1 << bit)
                if 7 <= bit <= 11:
                    rd, imm = 15 ^ (1 << (bit-7)), imm0
                else:
                    rd = 15
                    weight = -32 if bit == 12 else 1 << (bit-2)
                    imm = imm0 + weight * (-1 if h & (1 << bit) else 1)
                with self.subTest(pc=pc, bit=bit):
                    if name == 'c.lui' and imm == 0:
                        with self.assertRaises(ValueError):
                            probe.decode(changed_h.to_bytes(2, 'little'), pc)
                    else:
                        self.assertEqual(probe.decode(changed_h.to_bytes(2, 'little'), pc), (name, rd, imm, 2))
                    changed = bytearray(data)
                    changed[off:off+2] = changed_h.to_bytes(2, 'little')
                    with self.assertRaises(ValueError):
                        probe.validate(changed, source)

    def test_unknown_and_truncation(self):
        for raw in (b'', b'\x63\x10', b'\x00\x00', b'\x13\x00\x00\x00'):
            with self.assertRaises(ValueError):
                probe.decode(raw, 0x8a7a)

    def test_failure_snapshots(self):
        with patch.object(probe, 'validate', side_effect=ValueError('injected')):
            r = probe.run()
        self.assertFalse(r['static_checks_passed'])
        self.assertIsNone(r['evidence'])
        for path, digest in probe.PINS.items():
            self.assertEqual(r['sha256'][str(path)], {'pre': digest, 'post': digest})
        for path in probe.PINS:
            with patch.dict(probe.PINS, {path: '0'*64}):
                r = probe.run()
                self.assertIsNone(r['evidence'])
                self.assertIn('pre pin', r['error'])
                self.assertIn('post pin', r['error'])
                self.assertTrue(all('pre' in v and 'post' in v for v in r['sha256'].values()))

    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['--unknown']):
                p = subprocess.run([sys.executable, '-B'] + opt + [probe.__file__] + args,
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, 1)
                r = json.loads(p.stdout)
                self.assertIs(r['passed'], False)
                self.assertEqual(r['static_checks_passed'], not args)
                self.assertEqual(len(r['sha256']), 2)
                if args:
                    self.assertIsNone(r['evidence'])


if __name__ == '__main__':
    unittest.main()
