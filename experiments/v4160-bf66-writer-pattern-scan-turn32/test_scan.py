import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import scan


def fixture(op, rd, upper, add, store, source=4):
    # Independent encoder from field definitions; signed immediates are truncated.
    u = (upper & 0xfffff000) | (rd << 7) | op
    i = ((add & 4095) << 20) | (rd << 15) | (rd << 7) | 0x13
    s = store & 4095
    st = ((s >> 5) << 25) | (source << 20) | (rd << 15) | (1 << 12) | ((s & 31) << 7) | 0x23
    return b''.join(x.to_bytes(4, 'little') for x in (u, i, st))


class ScanTests(unittest.TestCase):
    def test_positive_arithmetic_and_alignment(self):
        cases = [
            (0x37, 0x2000c000, -2048, 1894, 0x8000),
            (0x17, 0x20004000, -2048, 1894, 0x8000),
            (0x37, 0x2000b000, 2047, 1895, 0x8000),
            (0x17, 0x20004000, -2048, 1892, 0x8002),
            # Negative upper, wrapping modulo 2^32, with boundary immediates.
            (0x17, 0xfffff000, -2048, 2046, 0x2000cf68),
            (0x17, 0x2000d000, -2048, 1894, 0xfffff000),
        ]
        for op, upper, add, store, base in cases:
            with self.subTest(op=op, base=base):
                hit = scan.scan(fixture(op, 9, upper, add, store), base)
                self.assertEqual(hit['hit_count'], 1)
                self.assertEqual(hit['hits'][0]['address'], 0x2000bf66)
                self.assertEqual(hit['hits'][0]['addi_signed'], add)
                self.assertEqual(hit['hits'][0]['sh_signed'], store)
                self.assertEqual(hit['hits'][0]['alignment'], 'aligned_32' if base % 4 == 0 else 'aligned_16_only')

    def test_multiple_hits_odd_base_and_last_boundary(self):
        good = fixture(0x37, 9, 0x2000c000, -2048, 1894)
        for base in (0x8000, 0x8001, 0xffffffff):
            with self.subTest(base=base):
                start = (-base) & 1
                data = b'\x00' * start + good + b'\x00\x00' + good
                result = scan.scan(data, base)
                self.assertEqual([hit['offset'] for hit in result['hits']], [start, start + 14])
                self.assertEqual([hit['pc'] for hit in result['hits']],
                                 [(base + start) & scan.MASK, (base + start + 14) & scan.MASK])
                self.assertEqual(sum(result['windows'].values()), 8)
                self.assertEqual(result['hits'][-1]['offset'], len(data) - 12)
                for hit in result['hits']:
                    self.assertEqual(hit['alignment'], 'aligned_32' if hit['pc'] % 4 == 0 else 'aligned_16_only')

    def test_distinct_target_excluded(self):
        good = fixture(0x37, 9, 0x2000c000, -2048, 1894)
        self.assertEqual(scan.scan(good, target=0x2000bf68)['hits'], [])
        self.assertEqual(scan.scan(good, target=0x2000bf66)['hit_count'], 1)

    def test_relationships_and_adjacency(self):
        good = fixture(0x37, 9, 0x2000c000, -2048, 1894)
        for bit in (32+7, 32+15, 64+15):
            bad = bytearray(good)
            bad[bit // 8] ^= 1 << (bit % 8)
            self.assertEqual(scan.scan(bad)['hit_count'], 0)
        self.assertEqual(scan.scan(good[:4] + b'\x01\x00\x01\x00' + good[4:])['hit_count'], 0)
        self.assertEqual(scan.scan(fixture(0x37, 0, 0x2000c000, -2048, 1894))['hit_count'], 0)
        self.assertEqual(scan.scan(b'')['hit_count'], 0)

    def test_each_pin_pre_and_post_drift(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            # Exercise the actual pin-reading implementation for every trusted input.
            for name, (rel, digest) in scan.PINS.items():
                real = (scan.ROOT / rel).read_bytes()
                self.assertEqual(hashlib.sha256(real).hexdigest(), digest)
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(real)
            with patch.object(scan, 'ROOT', root):
                self.assertTrue(scan.run()['bounded'])
                for name, (rel, _) in scan.PINS.items():
                    p = root / rel
                    original = p.read_bytes()
                    p.write_bytes(original + b'x')
                    self.assertFalse(scan.run()['bounded'], name)
                    p.write_bytes(original)
                    original_snapshot = scan.snapshot
                    calls = [0]
                    def changing():
                        calls[0] += 1
                        if calls[0] == 2:
                            p.write_bytes(original + b'x')
                        return original_snapshot()
                    with patch.object(scan, 'snapshot', side_effect=changing):
                        result = scan.run()
                    self.assertFalse(result['bounded'], name)
                    self.assertIn(name, result['inputs']['drift'])
                    p.write_bytes(original)

    def test_cli_both_modes(self):
        for flags in ([], ['-O']):
            proc = subprocess.run([sys.executable, *flags, str(Path(scan.__file__))], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertFalse(data['passed'])
            self.assertTrue(data['bounded'])
            self.assertEqual(sum(data['scan']['windows'].values()), (76800 - 12) // 2 + 1)
            self.assertEqual(data['scan']['hits'], [])
            self.assertEqual(data['scan']['hit_count'], 0)


if __name__ == '__main__':
    unittest.main()
