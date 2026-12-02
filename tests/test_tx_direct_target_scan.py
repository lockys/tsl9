import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('scan', ROOT / 'scripts/scan-tx-direct-targets.py')
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)


def jal(offset):
    n = offset & 0x1fffff
    return (0x6f | (n >> 20 & 1) << 31 | (n >> 1 & 0x3ff) << 21 |
            (n >> 11 & 1) << 20 | (n >> 12 & 0xff) << 12).to_bytes(4, 'little')


class ScanTests(unittest.TestCase):
    def test_jal_mutation_boundaries_and_truncation(self):
        args = dict(base=0x1000, start=0x1010, stop=0x1020)
        self.assertEqual(scan.scan(jal(0x12), **args)['external_interior_candidates'][0]['target'], 0x1012)
        for offset in (0x10, 0x20, 0x22, -2):
            self.assertFalse(scan.scan(jal(offset), **args)['external_interior_candidates'])
        self.assertFalse(scan.scan(jal(0x12)[:3], **args)['external_interior_candidates'])
        self.assertFalse(scan.scan(b'\x01\x00', **args)['external_interior_candidates'])

    def test_pair_and_unresolved(self):
        # auipc x5,0; jalr x0,18(x5)
        data = (0x297).to_bytes(4, 'little') + (0x01228067).to_bytes(4, 'little')
        args = dict(base=0x1000, start=0x1010, stop=0x1020)
        result = scan.scan(data, **args)
        self.assertEqual(result['external_interior_candidates'][0]['target'], 0x1012)
        self.assertTrue(any(x.get('sequential_pair') for x in result['indirect_encodings']))
        mutated = data[:4] + (0x01230067).to_bytes(4, 'little')
        self.assertFalse(scan.scan(mutated, **args)['external_interior_candidates'])
        self.assertTrue(any(x['kind'] == 'jalr' and not x['sequential_pair'] for x in scan.scan(mutated, **args)['indirect_encodings']))

    def test_compressed_jump_and_branch(self):
        # C.J +2 and C.BEQZ +2
        for word in (0xa009, 0xc009):
            result = scan.scan(word.to_bytes(2, 'little'), base=0x1000, start=0x1000, stop=0x1004)
            # Source inside range is not external.
            self.assertFalse(result['external_interior_candidates'])
            result = scan.scan(word.to_bytes(2, 'little'), base=0x1000, start=0x1001, stop=0x1004)
            self.assertEqual(result['external_interior_candidates'][0]['target'], 0x1002)


if __name__ == '__main__':
    unittest.main()
