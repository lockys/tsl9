import contextlib
import copy
import importlib.util
import io
import json
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location('audit', Path(__file__).with_name('audit.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (audit.BASE / 'measurement.json').read_bytes()
        cls.receipt = json.loads(cls.raw)

    def mutated(self, change):
        receipt = copy.deepcopy(self.receipt)
        change(receipt)
        raw = json.dumps(receipt).encode()
        # Bypass the outer pin independently so inner checks are exercised.
        with mock.patch.object(audit, 'RECEIPT_SHA', audit.digest(raw)):
            return audit.audit(raw)

    def test_pin_mismatch_and_control_unavailable(self):
        with mock.patch.object(audit, 'RECEIPT_SHA', '0' * 64), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(audit.main(), 1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['passed'])
        self.assertEqual(result['receipt']['status'], 'mismatch')
        self.assertIn('modes', result)
        self.assertEqual(result['negative_controls']['status'], 'unavailable')
        self.assertEqual(result['negative_controls']['reason'], 'baseline receipt pin mismatch')

    def test_empty_dependencies(self):
        # Controlled filesystem observations isolate the empty receipt set from
        # missing local NDK/build files and keep both depfile listings complete.
        hashes = {audit.resolve_recorded(k)[0]: v for k, v in self.receipt['modes']['c']['dependencies'].items()}
        depfile = ('unit.o: ' + ' '.join(audit.EXPECTED_DEPENDENCIES)).encode()
        original_read = Path.read_bytes

        def read(path):
            return depfile if path in (audit.BASE / 'c' / 'unit.d', audit.BASE / 'cpp' / 'unit.d') else original_read(path)

        def observe(path, expected=None):
            actual = expected if expected is not None else {'sha256': hashes.get(path, 'source')}
            return {'path': str(path), 'status': 'match' if expected is not None else 'observed', 'expected': expected, 'actual': actual}

        with mock.patch.object(audit.Path, 'read_bytes', autospec=True, side_effect=read), mock.patch.object(audit, 'observe', side_effect=observe):
            baseline = audit.audit(self.raw)
            self.assertEqual(baseline['receipt']['status'], 'match')
            for mode in ('c', 'cpp'):
                self.assertEqual(baseline['modes'][mode]['artifact_status'], 'match')
                self.assertEqual(baseline['modes'][mode]['dependency_status'], 'match')
            result = self.mutated(lambda r: r['modes']['c'].update(dependencies={}))
        self.assertEqual(result['receipt']['status'], 'match')
        self.assertEqual(result['modes']['c']['artifact_status'], 'match')
        self.assertEqual(result['modes']['cpp']['dependency_status'], 'match')
        self.assertEqual(result['modes']['c']['dependency_status'], 'incomplete_or_mismatch')
        self.assertEqual(result['modes']['c']['dependency_reason'], 'empty recorded dependency set')

    def test_missing_unit_object_record(self):
        result = self.mutated(lambda r: r['modes']['c']['artifacts'].pop('unit.o'))
        self.assertEqual(result['receipt']['status'], 'match')
        self.assertEqual(result['modes']['c']['artifact_status'], 'incomplete_or_mismatch')
        self.assertEqual(result['modes']['c']['artifacts']['unit.o']['status'], 'unrecorded')

    def test_control_layout_failure_retains_observations(self):
        raw = self.raw.replace(b'"passed": true', b'"passed":true', 1)
        original_read = Path.read_bytes
        with mock.patch.object(audit.Path, 'read_bytes', autospec=True) as read, mock.patch.object(audit, 'RECEIPT_SHA', audit.digest(raw)), contextlib.redirect_stdout(io.StringIO()) as out:
            # Delegate all non-receipt reads to the original implementation.
            read.side_effect = lambda p: raw if p == audit.BASE / 'measurement.json' else original_read(p)
            audit.main()
        result = json.loads(out.getvalue())
        self.assertEqual(result['receipt']['status'], 'match')
        self.assertIn('modes', result)
        self.assertEqual(result['negative_controls']['status'], 'unavailable')
        self.assertEqual(result['negative_controls']['reason'], 'unexpected recorded passed field layout')


if __name__ == '__main__':
    unittest.main()
