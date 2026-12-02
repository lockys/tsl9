import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('runtime_seal', ROOT / 'scripts/verify-runtime-loop-historical-seal.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class HistoricalSealTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = staticmethod(module.git_reader(ROOT))
        cls.raw = cls.reader(module.SEAL)
        cls.seal = json.loads(cls.raw)

    def test_actual_snapshot_fails_on_readme(self):
        with self.assertRaisesRegex(ValueError, 'historical member mismatch: .*README.md'):
            module.verify(self.reader)

    def test_commit_and_four_members_recoverable(self):
        self.assertEqual(module.digest(self.raw), module.SEAL_SHA256)
        for member in self.seal['members'][:-1]:
            data = self.reader(module.DIRECTORY + '/' + member['path'])
            self.assertEqual((len(data), module.digest(data)), (member['bytes'], member['sha256']))
        readme = self.reader(module.DIRECTORY + '/README.md')
        self.assertNotEqual((len(readme), module.digest(readme)), (self.seal['members'][-1]['bytes'], self.seal['members'][-1]['sha256']))

    def test_missing_commit_and_blob(self):
        with self.assertRaises(ValueError):
            module.git_reader(ROOT, '0' * 40)
        with self.assertRaises(ValueError):
            self.reader(module.DIRECTORY + '/missing-file')

    def test_corrupt_seal_and_member(self):
        for target in (module.SEAL, module.DIRECTORY + '/inspect-source.py'):
            def read(path):
                data = self.reader(path)
                return data + b'corrupt' if path == target else data
            with self.subTest(target=target), self.assertRaises(ValueError):
                module.verify(read)

    def test_synthetic_consistency_is_not_current_tree_or_replay(self):
        # Repair only an in-memory fixture, never the published seal.
        seal = json.loads(self.raw)
        data = self.reader(module.DIRECTORY + '/README.md')
        seal['members'][-1].update(bytes=len(data), sha256=module.digest(data))
        raw = json.dumps(seal).encode()
        def snapshot(path):
            return raw if path == module.SEAL else self.reader(path)
        with patch.object(module, 'SEAL_SHA256', module.digest(raw)):
            self.assertEqual(module.verify(snapshot), 5)
            def changed_tree(path):
                return snapshot(path) + b'changed'
            with self.assertRaisesRegex(ValueError, 'working tree differs'):
                module.verify(snapshot, changed_tree)

    def test_cli_does_not_claim_gate_pass(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/verify-runtime-loop-historical-seal.py')], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('README.md', result.stderr)
        self.assertNotIn('"historical_snapshot_consistent": true', result.stdout)


if __name__ == '__main__':
    unittest.main()
