import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
spec = importlib.util.spec_from_file_location('candidate_verify', ROOT / 'scripts/verify_v131_elf_candidates.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class CandidateVerification(unittest.TestCase):
    def test_real_candidates(self):
        result = m.verify()
        self.assertEqual(result['pt_load_count'], 2)
        self.assertEqual(len(result['rows']), 4)
        for row in result['rows']:
            c = row['comparison_at_paddr']
            self.assertEqual((c['overlap_bytes'], c['startup_gap_covered_bytes']), (0, 0))
            self.assertEqual(c['uncovered_by_reference_bytes'], row['mapping']['size'])

    def test_tampered_elf_bin_and_offset_rejected(self):
        elf = (ROOT / m.ELF).read_bytes()
        for path, sha, offset in m.CANDIDATES:
            binary = (ROOT / path).read_bytes()
            with self.assertRaises(ValueError):
                m.mapping(elf[:-1] + bytes([elf[-1] ^ 1]), binary, sha, offset)
            with self.assertRaises(ValueError):
                m.mapping(elf, bytes([binary[0] ^ 1]) + binary[1:], sha, offset)
            with self.assertRaises(ValueError):
                m.mapping(elf, binary, sha, offset + 1)

    def test_overlap_and_gap_are_not_assumed_equal(self):
        result = m.compare(b'abc', 0x6eb2b, [(0x6eb2b, b'x')])
        self.assertEqual(result, {'overlap_bytes': 1, 'mismatch_bytes': 1,
                                  'uncovered_by_reference_bytes': 2,
                                  'startup_gap_covered_bytes': 2})

    def test_bad_reference_pin_rejected(self):
        with self.assertRaises(ValueError):
            m.pinned(b'tampered', m.sparse.MAP_SHA)


if __name__ == '__main__':
    unittest.main()
