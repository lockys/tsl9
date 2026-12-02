"""Synthetic pin checks; never launch a compiler or target."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify


class PinTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.tools = root / 'bin'
        self.tools.mkdir()
        self.tool_pins = {}
        self.dep_pins = {}
        for names, pins, base in ((verify.TOOL_PINS, self.tool_pins, self.tools),
                                  (verify.DEPENDENCY_PINS, self.dep_pins, root)):
            for name in names:
                path = base / name
                path.parent.mkdir(parents=True, exist_ok=True)
                data = ('synthetic:' + name).encode()
                path.write_bytes(data)
                pins[name] = hashlib.sha256(data).hexdigest()
        for name, value in (('TOOLS', self.tools), ('TOOL_PINS', self.tool_pins),
                            ('DEPENDENCY_PINS', self.dep_pins)):
            p = patch.object(verify, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_each_dependency_missing_and_mismatch_before_launch(self):
        for name in self.dep_pins:
            path = self.tools.parent / name
            original = path.read_bytes()
            for missing in (False, True):
                with self.subTest(name=name, missing=missing):
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(original + b'changed')
                    with patch.object(verify.subprocess, 'run') as launch:
                        with self.assertRaisesRegex(ValueError, '^local pin ' +
                                ('missing: ' if missing else 'mismatch: ') + name.replace('.', r'\.') + '$'):
                            verify.run(['fake'], self.tools, {})
                        launch.assert_not_called()
                    path.write_bytes(original)

    def test_each_dependency_posthash_drift_discards_output(self):
        for name in self.dep_pins:
            path = self.tools.parent / name
            original = path.read_bytes()
            def launch(*args, **kwargs):
                path.write_bytes(original + b'drift')
                return type('Result', (), {'returncode': 0, 'stdout': 'observation', 'stderr': ''})()
            with self.subTest(name=name), patch.object(verify.subprocess, 'run', side_effect=launch) as mock:
                with self.assertRaisesRegex(ValueError, '^local pin mismatch: ' + name.replace('.', r'\.') + '$'):
                    verify.run(['fake'], self.tools, {})
                mock.assert_called_once()
            path.write_bytes(original)

    def test_valid_synthetic_pins_allow_mocked_launch(self):
        with patch.object(verify.subprocess, 'run') as launch:
            launch.return_value.returncode = 0
            launch.return_value.stdout = 'ok'
            launch.return_value.stderr = ''
            self.assertEqual(verify.run(['fake'], self.tools, {}), 'ok')
            launch.assert_called_once()


if __name__ == '__main__':
    unittest.main()
