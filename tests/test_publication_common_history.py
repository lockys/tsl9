import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('common', Path(__file__).resolve().parents[1] / 'scripts/diagnose-publication-common-history.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class CommonHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ, GIT_CONFIG_NOSYSTEM='1')).stdout.decode().strip()

    def entry(self, path, data, length=None, sha=None):
        import hashlib
        return {'path': path, 'bytes': len(data) if length is None else length, 'sha256': sha or hashlib.sha256(data).hexdigest()}

    def commit(self, files, entries):
        for path, data in files.items():
            (self.root / path).write_bytes(data)
        (self.root / 'publication-manifest.json').write_text(json.dumps({'files': entries}), encoding='utf-8')
        self.git('add', '.')
        self.git('commit', '-qm', 'synthetic')
        return self.git('rev-parse', 'HEAD')

    def test_single_candidate_and_full_inventory(self):
        old = self.commit({'a': b'old', 'b': b'x'}, [self.entry('a', b'old'), self.entry('b', b'x')])
        new = self.commit({'a': b'new bytes'}, [self.entry('a', b'new bytes', 3)])
        result = mod.investigate(str(self.root), new, old)
        self.assertEqual(result['selected_verified'], 1)
        self.assertEqual(result['historical_exact'], 2)

    def test_wrong_hash_and_missing_entry_fail_closed(self):
        old = self.commit({'a': b'old', 'b': b'old'}, [self.entry('a', b'old', sha='0' * 64)])
        new = self.commit({'a': b'new bytes', 'b': b'new bytes'}, [self.entry('a', b'new bytes', 3), self.entry('b', b'new bytes', 3)])
        result = mod.investigate(str(self.root), new, old)
        self.assertEqual(result['selected_historical_entry_mismatch'], 1)
        self.assertEqual(result['selected_missing_historical_entry'], 1)
        self.assertNotIn('selected_verified', result)

    def test_cannot_mix_later_manifest_or_unrelated_commit(self):
        first = self.commit({'a': b'old'}, [self.entry('a', b'old', sha='0' * 64)])
        self.commit({}, [self.entry('a', b'old')])
        final = self.commit({'a': b'new bytes'}, [self.entry('a', b'new bytes', 3)])
        self.assertEqual(mod.investigate(str(self.root), final, first)['selected_historical_entry_mismatch'], 1)
        with self.assertRaises(subprocess.CalledProcessError):
            mod.investigate(str(self.root), first, final)

    def test_missing_blob_and_wrong_length(self):
        old = self.commit({'a': b'old'}, [self.entry('a', b'old'), self.entry('b', b'old')])
        new = self.commit({'a': b'new bytes', 'b': b'new bytes'}, [self.entry('a', b'new bytes', 4), self.entry('b', b'new bytes', 3)])
        result = mod.investigate(str(self.root), new, old)
        self.assertEqual(result['selected_historical_length_mismatch'], 1)
        self.assertEqual(result['selected_missing_historical_blob'], 1)
        self.assertEqual(result['historical_missing_or_nonregular'], 1)

    def test_duplicate_manifest_rejected(self):
        entry = self.entry('a', b'x')
        with self.assertRaises(ValueError):
            mod.manifest(json.dumps({'files': [entry, entry]}).encode())


if __name__ == '__main__':
    unittest.main()
