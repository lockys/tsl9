import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
m = runpy.run_path(str(HERE / 'verify-integration.py'))
ROOT = m['ROOT']


class IntegrationComparisonTests(unittest.TestCase):
    def test_pinned_reference_and_negative_controls(self):
        reference = m['REFERENCE'].read_bytes()
        baseline = (ROOT / 'artifacts/offline-images/ID2966-V4.1.60-dispatch-149fc/NOT-FLASH-VALIDATED-v4160-source-c.bin').read_bytes()
        self.assertEqual(m['sha'](baseline), m['BASELINE'])
        self.assertEqual(m['check_comparison'](baseline, reference, 93), 93)
        self.assertEqual(m['check_comparison'](reference, reference, 0), 0)
        wrong = (ROOT / 'candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.bin').read_bytes()
        encoded = (ROOT / 'firmware-downloads/legacy-options-2026-10-20/evidence/ID-2966-V4.1.60/server-encoded.dat').read_bytes()
        mutated = bytearray(reference)
        mutated[0] ^= 1
        for bad in (wrong, encoded, mutated, reference[:-1]):
            with self.assertRaises(ValueError):
                m['check_comparison'](baseline, bad, 93)
        for index in (0, 0x8a56 - 0x8000):
            altered = bytearray(baseline)
            altered[index] ^= 1
            with self.assertRaises(ValueError):
                m['check_comparison'](altered, reference, 93)


if __name__ == '__main__':
    unittest.main()
