import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('historical_seal', ROOT / 'scripts/verify-register-historical-seal.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class HistoricalSealTests(unittest.TestCase):
    def setUp(self):
        self.read = module.git_reader(ROOT)

    def test_historical_seal(self):
        self.assertEqual(module.verify(self.read), 25)

    def test_missing_commit_fails(self):
        with self.assertRaises(ValueError):
            module.git_reader(ROOT, '0' * 40)

    def test_polluted_seal_fails(self):
        def polluted(path):
            return self.read(path) + b' ' if path.endswith('/seal.json') else self.read(path)
        with self.assertRaisesRegex(ValueError, 'seal identity mismatch'):
            module.verify(polluted)

    def test_polluted_member_fails(self):
        def polluted(path):
            return self.read(path) + b' ' if path.endswith('/check.py') else self.read(path)
        with self.assertRaisesRegex(ValueError, 'historical member mismatch'):
            module.verify(polluted)

    def test_worktree_difference_fails_closed(self):
        def different(path):
            return self.read(path) + b' ' if path.endswith('/check.py') else self.read(path)
        with self.assertRaisesRegex(ValueError, 'working tree differs'):
            module.verify(self.read, different)

    def test_snapshot_comparison_success(self):
        self.assertEqual(module.verify(self.read, self.read), 25)


if __name__ == '__main__':
    unittest.main()
