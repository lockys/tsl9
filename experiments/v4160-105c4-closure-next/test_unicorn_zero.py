import importlib.util
import unittest
from unittest import mock

import unicorn_zero as probe


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = probe.BIN.read_bytes()

    def test_bad_image_is_rejected_before_tool_lookup(self):
        bad = bytearray(self.raw)
        bad[0] ^= 1
        with mock.patch.object(probe.importlib, 'import_module') as load:
            with self.assertRaisesRegex(ValueError, 'image identity'):
                probe.probe(bad)
            load.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'image identity'):
            probe.probe(self.raw[:-1])

    def test_missing_tool_is_not_success(self):
        missing = ModuleNotFoundError("No module named 'unicorn'", name='unicorn')
        with mock.patch.object(probe.importlib, 'import_module', side_effect=missing):
            self.assertEqual(probe.probe(self.raw)['status'], 'UNAVAILABLE')

    def test_broken_dependency_is_not_reported_missing(self):
        missing = ModuleNotFoundError("No module named 'dependency'", name='dependency')
        with mock.patch.object(probe.importlib, 'import_module', side_effect=missing):
            with self.assertRaises(ModuleNotFoundError):
                probe.probe(self.raw)

    def test_present_is_still_incomplete(self):
        with mock.patch.object(probe.importlib, 'import_module') as load:
            load.return_value.__version__ = 'test-only'
            self.assertEqual(probe.probe(self.raw)['status'], 'INCOMPLETE')

    def test_independent_execution_not_implemented(self):
        if importlib.util.find_spec('unicorn') is None:
            self.skipTest('Unicorn unavailable; no 256-byte differential execution')
        self.skipTest('Unicorn present, but differential executor is not implemented')


if __name__ == '__main__':
    unittest.main()
