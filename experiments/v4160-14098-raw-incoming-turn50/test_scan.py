import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import scan


def jal(n, rd=0):
    n &= 0x1fffff
    return (0x6f | rd << 7 | (n >> 20 & 1) << 31 | (n >> 1 & 0x3ff) << 21 |
            (n >> 11 & 1) << 20 | (n >> 12 & 0xff) << 12).to_bytes(4, 'little')


def cj(n, funct=5):
    n &= 0xfff
    return (funct << 13 | 1 | (n >> 11 & 1) << 12 | (n >> 4 & 1) << 11 |
            (n >> 8 & 3) << 9 | (n >> 10 & 1) << 8 | (n >> 6 & 1) << 7 |
            (n >> 7 & 1) << 6 | (n >> 1 & 7) << 3 | (n >> 5 & 1) << 2).to_bytes(2, 'little')


class Tests(unittest.TestCase):
    def test_extrema_and_bit_mapping(self):
        for encode, bits, op in ((jal, 21, 'jal'), (cj, 12, 'c.j')):
            for n in [-(1 << (bits-1)), (1 << (bits-1))-2, -2, 0, 2] + [1 << i for i in range(1, bits-1)]:
                with self.subTest(op=op, n=n):
                    self.assertEqual(scan.decode(encode(n), 0xfffffffe), (op, n, (0xfffffffe+n) & 0xffffffff))
        self.assertEqual(scan.decode(cj(-2, 1), 0), ('c.jal', -2, 0xfffffffe))
        self.assertEqual(scan.decode(jal(2, 31), 0), ('jal', 2, 2))

    def test_opcodes_and_truncation(self):
        self.assertIsNone(scan.decode(b'\x63\x00\x00\x00', 0))
        self.assertIsNone(scan.decode(jal(0)[:2], 0))
        self.assertIsNone(scan.decode(cj(0, 4), 0))
        self.assertIsNone(scan.decode(b'\x00\x00', 0))
        self.assertEqual(scan.scan(b'\x00' + cj(0) + b'\x00', 0, 1), [])

    def test_actual_semantic_mutation(self):
        raw = cj(-1700)
        self.assertEqual(scan.decode(raw, 0x1473c), ('c.j', -1700, 0x14098))
        changed = (int.from_bytes(raw, 'little') ^ (1 << 3)).to_bytes(2, 'little')
        self.assertEqual(scan.decode(changed, 0x1473c), ('c.j', -1698, 0x1409a))
        self.assertEqual(len(scan.scan(raw, 0x1473c)), 1)
        self.assertEqual(scan.scan(changed, 0x1473c), [])

    def test_reference_and_integrity_on_exception_and_mutation(self):
        original = scan.REFERENCE.read_bytes()
        result = scan.run()
        self.assertFalse(result['passed'], result)
        self.assertTrue(result['bounded_passed'], result)
        self.assertEqual(result['input_before'], result['input_after'])
        known = [h for h in result['hits'] if h['address'] == 0x1473c]
        self.assertEqual(known[0]['raw'], cj(-1700).hex())
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'copy.bin'
            p.write_bytes(original)
            def fail(_):
                raise RuntimeError('intentional')
            r = scan.run(p, fail)
            self.assertFalse(r['passed'])
            self.assertEqual(r['input_before'], r['input_after'])
            def mutate(data):
                b = bytearray(data)
                b[0x1473c - scan.BASE] ^= 8
                p.write_bytes(b)
                raise RuntimeError('intentional after mutation')
            r = scan.run(p, mutate)
            self.assertFalse(r['passed'])
            self.assertNotEqual(r['input_before'], r['input_after'])
            self.assertIn('integrity_error', r)
            self.assertFalse(r['bounded_passed'])
            self.assertTrue({'size', 'hits', 'count'}.isdisjoint(r))
            p.write_bytes(original)
            def mutate_after_scan(data):
                hits = scan.scan(data)
                p.write_bytes(data + b'\x00')
                return hits
            r = scan.run(p, mutate_after_scan)
            self.assertFalse(r['bounded_passed'])
            self.assertNotEqual(r['input_before'], r['input_after'])
            self.assertTrue({'size', 'hits', 'count'}.isdisjoint(r))
            p.unlink()
            r = scan.run(p)
            self.assertFalse(r['passed'])
            self.assertIsNone(r['input_after'])

    def test_cli(self):
        for flags in (['-B'], ['-OB']):
            for args in ([], ['--unknown']):
                with self.subTest(flags=flags, args=args):
                    proc = subprocess.run([sys.executable, *flags, str(Path(scan.__file__)), *args],
                                          capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    result = json.loads(proc.stdout)
                    self.assertFalse(result['passed'])
                    self.assertEqual(result['bounded_passed'], not args)
                    self.assertEqual(result['input_before'], scan.SHA256)
                    self.assertEqual(result['input_after'], scan.SHA256)
                    if args:
                        self.assertIn('error', result)
                        self.assertTrue({'size', 'hits', 'count'}.isdisjoint(result))


if __name__ == '__main__':
    unittest.main()
