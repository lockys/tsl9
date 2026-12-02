import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('length_history', Path(__file__).resolve().parents[1] / 'scripts/diagnose-publication-length-history.py')
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class LengthHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ, GIT_CONFIG_NOSYSTEM='1')).stdout

    def commit(self, files, entries):
        for path, data in files.items():
            (self.root / path).write_bytes(data)
        (self.root / 'publication-manifest.json').write_text(json.dumps({'files': entries}), encoding='utf-8')
        self.git('add', '.')
        self.git('commit', '-qm', 'synthetic')

    def entry(self, path, data, length=None, sha=None):
        return {'path': path, 'bytes': len(data) if length is None else length, 'sha256': sha or mod.digest(data)}

    def test_verified_candidate_and_non_newline_difference(self):
        old, new = b'original', b'changed-content'
        self.commit({'a': old}, [self.entry('a', old)])
        self.commit({'a': new}, [self.entry('a', new, len(old))])
        result = mod.investigate(str(self.root), 'HEAD')
        self.assertEqual(result['selected'], 1)
        self.assertEqual(result['historical_manifest_matches_candidate'], 1)
        self.assertEqual(result['candidate_other_bytes'], 1)

    def test_wrong_historical_hash_is_not_verified(self):
        old, new = b'old', b'new-content'
        self.commit({'a': old}, [self.entry('a', old, sha='0' * 64)])
        self.commit({'a': new}, [self.entry('a', new, len(old))])
        result = mod.investigate(str(self.root), 'HEAD')
        self.assertEqual(result['no_matching_manifest_at_candidate_revisions'], 1)
        self.assertNotIn('historical_manifest_matches_candidate', result)

    def test_other_path_cannot_supply_candidate_and_wrong_current_hash_excluded(self):
        self.commit({'a': b'long', 'b': b'x'}, [self.entry('a', b'long')])
        self.commit({'a': b'longer'}, [self.entry('a', b'longer', 1), self.entry('b', b'x', 2, '0' * 64)])
        result = mod.investigate(str(self.root), 'HEAD')
        self.assertEqual(result['selected'], 1)
        self.assertEqual(result['not_found_bounded'], 1)
        self.assertNotIn('found', result)

    def test_difference_requires_exact_normalized_bytes(self):
        self.assertEqual(mod.difference(b'a\r\n', b'a\n'), 'crlf_only')
        self.assertEqual(mod.difference(b'a\r\n', b'b\n'), 'other_bytes')


if __name__ == '__main__':
    unittest.main()
