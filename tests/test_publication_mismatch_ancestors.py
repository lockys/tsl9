import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('audit', Path(__file__).resolve().parents[1] / 'scripts/diagnose-publication-mismatch-ancestors.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AncestorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ, GIT_CONFIG_NOSYSTEM='1')).stdout.decode().strip()

    def commit(self, files, entries):
        for path, data in files.items():
            (self.root / path).write_bytes(data)
        (self.root / 'publication-manifest.json').write_text(json.dumps({'files': entries}), encoding='utf-8')
        self.git('add', '.')
        self.git('commit', '-qm', 'fixture')
        return self.git('rev-parse', 'HEAD')

    def entry(self, path, data, length=None):
        return {'path': path, 'bytes': len(data) if length is None else length, 'sha256': hashlib.sha256(data).hexdigest()}

    def test_exact_joint_match_and_metadata_provenance(self):
        entries = [self.entry('a', b'old'), self.entry('b', b'foo')]
        old = self.commit({'a': b'old', 'b': b'foo'}, entries)
        tip = self.commit({'a': b'new', 'b': b'bar'}, entries)
        result = audit.investigate(str(self.root), tip, 2)
        self.assertEqual(result['found_at_same_path'], 2)
        self.assertEqual(result['common_commits'], [{'commit': old, 'matching_manifest_entries': 2}])
        with self.assertRaises(ValueError):
            audit.investigate(str(self.root), tip, 3)

    def test_no_cross_path_no_length_only_and_no_common_commit(self):
        entries = [self.entry('a', b'aaa'), self.entry('b', b'bbb'), self.entry('c', b'ccc', 4)]
        self.commit({'a': b'aaa', 'b': b'xxx', 'c': b'ccc'}, entries)
        self.commit({'a': b'xxx', 'b': b'bbb'}, entries)
        tip = self.commit({'a': b'bbb', 'b': b'aaa', 'c': b'xxx'}, entries)
        result = audit.investigate(str(self.root), tip, 3)
        self.assertEqual(result['found_at_same_path'], 2)
        self.assertEqual(result['not_found_bounded'], 1)
        self.assertEqual(result['common_commit_count'], 0)
        self.assertEqual(result['maximum_per_commit'], 1)
        with self.assertRaises(ValueError):
            original = audit.MAX_COMMITS
            try:
                audit.MAX_COMMITS = 1
                audit.investigate(str(self.root), tip)
            finally:
                audit.MAX_COMMITS = original


if __name__ == '__main__':
    unittest.main()
