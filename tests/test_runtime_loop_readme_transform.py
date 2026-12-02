import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('transform', ROOT / 'scripts/verify-runtime-loop-readme-transform.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class TransformTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.oldline = m.PREFIX + b'x' * (109 - len(m.PREFIX) - 1) + b'\n'
        self.blobs = {'README.md': b'before\n' + self.oldline + b'after\n',
                      'final-audit.json': b'seal', 'contract.json': b'contract'}
        self.sources = {name: ('commit', 'blob') for name in self.blobs}
        self.patches = [patch.object(m.mixed, 'SOURCES', self.sources),
                        patch.object(m.mixed, 'verify', return_value=2),
                        patch.object(m, 'OLD_LINE_SHA256', hashlib.sha256(self.oldline).hexdigest())]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        for name, data in self.blobs.items():
            (self.root / name).write_bytes(m.transform(data) if name == 'README.md' else data)

    def read(self, name, commit, blob):
        return self.blobs[name]

    def test_positive(self):
        self.assertEqual(m.verify(self.read, self.root), 2)

    def test_current_mutations_missing_and_extra(self):
        for name in self.blobs:
            path = self.root / name
            original = path.read_bytes()
            for changed in (original + b' ', original.replace(b'\n', b'\r\n')):
                if changed == original:
                    continue
                path.write_bytes(changed)
                with self.subTest(name=name), self.assertRaises(ValueError):
                    m.verify(self.read, self.root)
            path.unlink()
            with self.assertRaises(ValueError):
                m.verify(self.read, self.root)
            path.write_bytes(original)
        (self.root / 'extra').write_bytes(b'')
        with self.assertRaises(ValueError):
            m.verify(self.read, self.root)

    def test_old_line_changed_or_duplicated(self):
        for data in (self.oldline + self.oldline, self.oldline.replace(b'x', b'y', 1), b'no command\n'):
            with self.assertRaises(ValueError):
                m.transform(data)

    def test_historical_failure_propagates(self):
        with patch.object(m.mixed, 'verify', side_effect=ValueError('bad seal')):
            with self.assertRaises(ValueError):
                m.verify(self.read, self.root)

    def test_real_cli(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/verify-runtime-loop-readme-transform.py')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"full_proof": false', result.stdout)


if __name__ == '__main__':
    unittest.main()
