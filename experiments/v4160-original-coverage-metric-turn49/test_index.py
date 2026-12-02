import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('coverage_index', HERE / 'index.py')
index = importlib.util.module_from_spec(spec)
spec.loader.exec_module(index)


class AuditTest(unittest.TestCase):
    def test_metric(self):
        result = index.audit()
        self.assertEqual(result['percent'], '95.75260416666666666666666667')
        self.assertEqual(result['percent_rounded_2dp'], '95.75')
        self.assertFalse(result['global'])
        self.assertFalse(result['full_image_verified'])

    def test_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path, _ in index.INPUTS.values():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(index.ROOT / path, target)
            for name, (path, _) in index.INPUTS.items():
                target = root / path
                original = target.read_bytes()
                target.write_bytes(original + b'!')
                with self.subTest(name=name), self.assertRaises(ValueError):
                    index.audit(root)
                target.write_bytes(original)

    def test_changes_between_snapshots_rejected(self):
        real_snapshot = index.snapshot
        calls = 0
        def changed(root, phase):
            nonlocal calls
            calls += 1
            data, errors = real_snapshot(root, phase)
            if calls == 2:
                data['readme'] += b'changed'
            return data, errors
        with patch.object(index, 'snapshot', side_effect=changed):
            with self.assertRaises(ValueError):
                index.audit()

    def test_cli_and_global(self):
        for optimized in (False, True):
            for global_check in (False, True):
                command = [sys.executable] + (['-O'] if optimized else []) + [str(HERE / 'index.py')] + (['--global'] if global_check else [])
                result = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(result.returncode, 1, result.stderr)
                output = json.loads(result.stdout)
                self.assertFalse(output['passed'])
                self.assertTrue(output['audit_passed'])
                self.assertFalse(output['global'])

    def test_validation_error_and_separate_drift(self):
        real_snapshot = index.snapshot
        def snapshot(root, phase):
            data, errors = real_snapshot(root, phase)
            if phase == 'post':
                data['readme'] += b'drift'
                errors.append('post readme: hash mismatch')
            return data, errors
        with patch.object(index, 'snapshot', side_effect=snapshot), \
             patch.object(index, 'validate', side_effect=index.ValidationError('unexpected receipt field: schema')):
            with self.assertRaises(index.AuditError) as caught:
                index.audit()
        self.assertEqual(caught.exception.errors, ['validation: unexpected receipt field: schema',
                         'post readme: hash mismatch', 'readme: changed during audit'])

    def test_missing_inputs_attempted_in_both_phases(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(index.AuditError) as caught:
                index.audit(Path(tmp))
        self.assertEqual(caught.exception.errors, [f'{phase} {name}: read failed'
                         for phase in ('pre', 'post') for name in index.INPUTS])

    def test_unsupported_arguments_sanitized(self):
        result = subprocess.run([sys.executable, str(HERE / 'index.py'), '--secret-value'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('secret-value', result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output['errors'], ['unsupported arguments'])
        self.assertFalse(output['passed'])
        self.assertNotIn('metric', output)

    def test_failure_has_no_metric(self):
        with patch.object(index, 'audit', side_effect=index.AuditError(['pre receipt: read failed'])):
            from io import StringIO
            with patch('sys.stdout', new_callable=StringIO) as out:
                self.assertEqual(index.main([]), 1)
                output = json.loads(out.getvalue())
                self.assertEqual(output['errors'], ['pre receipt: read failed'])
                self.assertNotIn('metric', output)


if __name__ == '__main__':
    unittest.main()
