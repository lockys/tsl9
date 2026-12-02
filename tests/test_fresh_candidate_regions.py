import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('regions', ROOT / 'scripts/verify-fresh-candidate-regions.py')
regions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(regions)


class RegionChecks(unittest.TestCase):
    def test_reference_and_candidate_mutations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            c, cpp, ref = (root / name for name in ('c', 'cpp', 'ref'))
            image = bytes(regions.SIZE)
            c.write_bytes(image)
            cpp.write_bytes(image)
            original_digest = regions.EXPECTED
            regions.EXPECTED = hashlib.sha256(image).hexdigest()
            self.addCleanup(setattr, regions, 'EXPECTED', original_digest)
            reference = bytearray(image)
            for lo, hi in regions.EXPECTED_RANGES:
                reference[lo-regions.BASE:hi-regions.BASE] = b'\x01' * (hi-lo)
            ref.write_bytes(reference)
            self.assertEqual(regions.verify(c, cpp, ref)['different_bytes'], 93)
            reference[0x14056-regions.BASE] = 1  # excluded reference region
            ref.write_bytes(reference)
            self.assertTrue(regions.verify(c, cpp, ref)['passed'])
            reference[0] = 1
            ref.write_bytes(reference)
            with self.assertRaisesRegex(ValueError, 'differences changed'):
                regions.verify(c, cpp, ref)
            cpp.write_bytes(image[:-1] + b'\x01')
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                regions.verify(c, cpp, ref)


if __name__ == '__main__':
    unittest.main()
