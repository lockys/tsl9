"""Offline regression tests; no firmware execution."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location('entry_check', Path(__file__).with_name('check.py'))
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

EXPECTED = [(0x1406c, 'branch', 0, 11, 15, 0x1408e),
            (0x14070, 'branch', 6, 15, 11, 0x140a6),
            (0x14078, 'branch', 0, 11, 15, 0x1408e),
            (0x1407c, 'branch', 6, 11, 15, 0x140ba),
            (0x1408a, 'branch', 6, 14, 15, 0x140ba),
            (0x14094, 'jal', 1, 0x9c4a)]


class CheckTests(unittest.TestCase):
    def test_decode_and_mutations(self):
        self.assertEqual(check.decode(check.REFERENCE), EXPECTED)
        self.assertEqual(check.check_mutations(check.REFERENCE, EXPECTED), (528, 192))
        with self.assertRaises(ValueError):
            check.decode(b'\x03')

    def test_mutation_controls_fail_closed(self):
        with mock.patch.object(check, 'require_identity', return_value=None):
            with self.assertRaisesRegex(ValueError, 'identity bit mutation accepted'):
                check.check_mutations(check.REFERENCE, EXPECTED)
        with mock.patch.object(check, 'decode', return_value=EXPECTED):
            with self.assertRaisesRegex(ValueError, 'control instruction bit mutation accepted'):
                check.check_mutations(check.REFERENCE, EXPECTED)

    def test_main_fails_closed(self):
        with mock.patch.object(check, 'BIN') as binary:
            binary.read_bytes.return_value = b'wrong'
            with self.assertRaisesRegex(ValueError, 'BIN identity differs'):
                check.main()
        with mock.patch.object(check, 'check_mutations', side_effect=ValueError('negative control')):
            with self.assertRaisesRegex(ValueError, 'negative control'):
                check.main()

    def test_main_reports_partial_evidence(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(check.main(), 1)
        report = json.loads(output.getvalue())
        self.assertTrue(report['local_checks'])
        self.assertFalse(report['passed'])
        self.assertEqual(report['negative_controls'], {
            'identity_bit_mutations': 528,
            'control_instruction_bit_mutations_decoded': 192,
            'candidate_structure_mutations': 1,
        })


if __name__ == '__main__':
    unittest.main()
