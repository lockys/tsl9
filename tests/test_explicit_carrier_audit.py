import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('carrier_audit', ROOT / 'scripts/audit-explicit-carriers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
CANDIDATE = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin'


class CarrierAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = CANDIDATE.read_bytes()
        cls.records = audit.load_records()

    def test_actual_carriers(self):
        result = audit.validate(self.image, self.records)
        self.assertEqual(sum(r['length'] for r in result), 125)
        self.assertEqual(len(result), 32)

    def test_missing(self):
        with self.assertRaises(ValueError):
            audit.validate(self.image, self.records[:-1])

    def test_overlap(self):
        records = copy.copy(self.records)
        records[-1] = records[0]
        with self.assertRaises(ValueError):
            audit.validate(self.image, records)

    def test_carrier_contamination(self):
        records = copy.copy(self.records)
        start, data, source = records[0]
        records[0] = (start, bytes([data[0] ^ 1]) + data[1:], source)
        with self.assertRaises(ValueError):
            audit.validate(self.image, records)

    def test_candidate_contamination(self):
        image = bytearray(self.image)
        image[-1] ^= 1
        with self.assertRaises(ValueError):
            audit.validate(image, self.records)


if __name__ == '__main__':
    unittest.main()
