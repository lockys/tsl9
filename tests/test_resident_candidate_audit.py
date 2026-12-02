import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('audit', ROOT / 'scripts/audit-resident-candidates.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class ResidentAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mem = {k: audit.load(audit.BASE / p, h) for k, (p, h) in audit.MAPS.items()}

    def test_versions_and_hole(self):
        old, new = map(audit.describe, (self.mem['v131'], self.mem['v140']))
        self.assertTrue(old['matches_21_byte_app_literal'])
        self.assertFalse(new['matches_21_byte_app_literal'])
        self.assertEqual(old['coverage_at_v131_copy_source_missing'], [['0x6eb2c', '0x6eb30']])
        with self.assertRaises(ValueError):
            audit.read(self.mem['v131'], 0x6eb2c, 4)

    def test_changed_map_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, 'source-map.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'untrusted'):
                audit.load(Path(tmp), audit.MAPS['v131'][1])

    def test_tampered_segment_rejected_even_with_matching_test_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / 'x.bin').write_bytes(b'x')
            seg = {'path': 'x.bin', 'start': 0, 'end_exclusive': 1, 'bytes': 1, 'sha256': audit.digest(b'y')}
            m = {'passed': True, 'segments': [seg] * 17}
            raw = json.dumps(m).encode()
            (d / 'source-map.json').write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'invalid segment'):
                audit.load(d, audit.digest(raw))

    def test_marker_change_and_missing_byte(self):
        memory = self.mem['v131'].copy()
        pointer = int(audit.describe(memory)['version_pointer'], 16)
        memory[pointer + 20] ^= 1
        self.assertFalse(audit.describe(memory)['matches_21_byte_app_literal'])
        del memory[pointer + 1]
        with self.assertRaisesRegex(ValueError, 'unrecorded'):
            audit.describe(memory)


if __name__ == '__main__':
    unittest.main()
