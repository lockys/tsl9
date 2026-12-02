import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock


spec = importlib.util.spec_from_file_location('gap_audit', Path(__file__).with_name('audit.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class SnapshotTests(unittest.TestCase):
    def test_postread_changes_suppress_results(self):
        json_path = audit.ROOT / audit.JSON_PATH
        bin_path = audit.ROOT / audit.BIN_PATH
        snapshots = {json_path: json_path.read_bytes(), bin_path: bin_path.read_bytes()}
        changed_bin = bytearray(snapshots[bin_path])
        changed_bin[0] ^= 1  # Outside the audited slice.
        variants = [(json_path, snapshots[json_path] + b' \n', 'JSON changed during audit'),
                    (bin_path, bytes(changed_bin), 'BIN changed during audit')]
        for changed_path, changed_bytes, error in variants:
            with self.subTest(error=error):
                counts = {json_path: 0, bin_path: 0}

                def read_bytes(path):
                    counts[path] += 1
                    if path == changed_path and counts[path] == 2:
                        return changed_bytes
                    return snapshots[path]

                output = io.StringIO()
                with mock.patch.object(Path, 'read_bytes', read_bytes), \
                     mock.patch.object(sys, 'argv', ['audit.py']), \
                     contextlib.redirect_stdout(output):
                    self.assertEqual(audit.main(), 1)
                result = json.loads(output.getvalue())
                self.assertEqual(result, {'passed': False, 'local_checks_passed': False,
                                          'scope': 'raw data only; not preprocessing, CFG, pure C, execution or hardware proof',
                                          'error': error})
                self.assertEqual(counts, {json_path: 2, bin_path: 2})

    def test_unchanged_snapshots_publish_local_checks(self):
        result = audit.audit(audit.JSON_PATH, audit.BIN_PATH)
        self.assertTrue(result['local_checks_passed'])
        self.assertIn('negative_checks', result)


if __name__ == '__main__':
    unittest.main()
