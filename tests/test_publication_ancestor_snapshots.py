import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('snapshots', Path(__file__).resolve().parents[1] / 'scripts/check-publication-ancestor-snapshots.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class SnapshotTests(unittest.TestCase):
    def test_combined_failures_and_exact(self):
        sha = hashlib.sha256(b'x').hexdigest()
        entries = {p: {'bytes': n, 'sha256': h} for p, n, h in (
            ('ok', 1, sha), ('missing', 1, sha), ('link', 1, sha),
            ('length', 2, sha), ('hash', 1, '0' * 64), ('both', 2, '0' * 64))}
        tree = {p: (b'100644', b'blob', 'oid') for p in ('ok', 'length', 'hash', 'both')}
        tree['link'] = (b'120000', b'blob', 'oid')
        result = mod.compare(entries, tree, lambda oid: (1, sha), 6)
        self.assertEqual(result, {'entries': 6, 'exact': 1, 'missing': 1, 'nonregular': 1, 'length_mismatch': 2, 'hash_mismatch': 2})

    def test_invalid_inventory_path_and_duplicates(self):
        entry = {'path': 'a', 'bytes': 1, 'sha256': '0' * 64}
        with self.assertRaises(ValueError):
            mod.compare({'a': entry}, {}, None, 2)
        for path in ('../a', '/a', 'a//b', 'a\\b'):
            with self.assertRaises(ValueError):
                mod.compare({path: entry}, {}, None, 1)
        with self.assertRaises(ValueError):
            mod.history.manifest(json.dumps({'files': [entry, entry]}).encode())

    def test_no_cross_commit_mixing_or_unrelated_candidate(self):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            def git(*args):
                return subprocess.run(['git', '-C', root, *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode().strip()
            git('init', '-q'); git('config', 'user.email', 'test@example.invalid'); git('config', 'user.name', 'Test')
            p = Path(root)
            (p / 'a').write_bytes(b'old')
            entry = {'path': 'a', 'bytes': 3, 'sha256': hashlib.sha256(b'new').hexdigest()}
            (p / 'publication-manifest.json').write_text(json.dumps({'files': [entry]}), encoding='utf-8')
            git('add', '.'); git('commit', '-qm', 'old'); old = git('rev-parse', 'HEAD')
            (p / 'a').write_bytes(b'new'); git('add', '.'); git('commit', '-qm', 'new'); new = git('rev-parse', 'HEAD')
            self.assertEqual(mod.investigate(root, old, new, 1)['hash_mismatch'], 1)
            self.assertEqual(mod.investigate(root, new, new, 1)['exact'], 1)
            with self.assertRaises(subprocess.CalledProcessError):
                mod.investigate(root, new, old, 1)


if __name__ == '__main__':
    unittest.main()
