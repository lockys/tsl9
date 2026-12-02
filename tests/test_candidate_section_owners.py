import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('owners', ROOT / 'scripts/audit-candidate-section-owners.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
CANDIDATE = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin'


class SectionOwners(unittest.TestCase):
    def test_bounded_example(self):
        data = CANDIDATE.read_bytes()[0xb584 - 0x8000:0xb594 - 0x8000]
        self.assertEqual(mod.sha(data), '659db4af3417248f08313742cd44538098daf1a4d9e4a30842e41a4f906fc44c')
        source = (ROOT / 'src/native/receive/remaining_record_dispatch.c').read_text()
        self.assertIn('auipc a0, 0x20001', source)
        self.assertIn('tsl9_record_dispatch_provider_b584', source)

    @unittest.skipUnless(os.environ.get('TSL9_SELECTED_BUILD'), 'set TSL9_SELECTED_BUILD to a selected/build directory')
    def test_full_section_attribution_and_reject_bad_candidate(self):
        build = Path(os.environ['TSL9_SELECTED_BUILD'])
        for mode in ('c', 'cpp'):
            result = mod.audit(build, mode, CANDIDATE)
            self.assertEqual((result['sections'], result['bytes']), (6266, 73672))
            self.assertEqual(result['owners_by_size'][0], {'source': 'src/native/receive/remaining_record_dispatch.c', 'bytes': 6022})
            record = next(x for x in result['records'] if x['start'] == 0xb584)
            self.assertEqual((record['end'], record['relocations']), (0xb594, 0))
            self.assertEqual(record['pre_sha256'], record['linked_sha256'])
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'candidate.bin'
            data = bytearray(CANDIDATE.read_bytes()); data[0] ^= 1
            bad.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'candidate mismatch'):
                mod.audit(build, 'c', bad)


if __name__ == '__main__':
    unittest.main()
