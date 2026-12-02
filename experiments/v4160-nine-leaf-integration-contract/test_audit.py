import contextlib
import errno
import io
import json
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest import mock
import audit

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Local regression pins only; these are not external trust or approval.
        raw = audit.snapshot(audit.PREP)
        audit.require(audit.sha(raw) == '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d', 'prep pin')
        cls.p = audit.constants(raw)
        inventory = audit.snapshot(audit.INV)
        audit.require(audit.sha(inventory) == '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348', 'inventory pin')
        inv = audit.strict(inventory)
        cls.inventory = inv
        audit.require(len(inv) == 440, 'inventory count')
        def baseline(path):
            data = audit.snapshot(audit.BASE / path)
            audit.require(audit.sha(data) == inv[path], 'baseline pin: ' + path)
            return data
        cls.source = baseline(audit.SOURCE)
        cls.manifest = baseline('src/source-build-manifest.json')
        cls.support = baseline('scripts/source-build-support.py')

    def fails(self, message, function, *args):
        with self.assertRaisesRegex(ValueError, '^' + message + '$'):
            function(*args)

    def run_main(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(audit.main(), 1)
        return json.loads(output.getvalue())

    def test_main_complete_pinned_baseline(self):
        result = self.run_main()
        self.assertIs(result['passed'], False)
        self.assertEqual(result['optimize'], sys.flags.optimize)
        self.assertEqual(result['reason'], 'FAIL-CLOSED: snapshots and local pins cannot approve integration')
        checks = result['checks']
        self.assertEqual(set(checks), {'candidate_source', 'formal_vs_seven_baseline',
                                      'new_leaf_paths_absent', 'baseline_manifest_guards'})
        self.assertTrue(checks['candidate_source']['changed'])
        self.assertTrue(checks['candidate_source']['only_two_exact_replacements'])
        self.assertEqual(checks['candidate_source']['sha256'], audit.sha(audit.candidate(self.source, self.p)))
        observations = checks['formal_vs_seven_baseline']
        leaves = sorted(x for x in self.inventory if x.startswith('src/native/receive/state_leaf_')
                        and x.endswith('.c') and x != audit.SOURCE)
        paths = [audit.SOURCE] + leaves + ['src/source-build-manifest.json', 'scripts/source-build-support.py',
                                          'scripts/verify-curated-source.py', 'scripts/verify-source-aggregate.py']
        self.assertEqual(len(leaves), 7)
        self.assertEqual(set(observations), set(paths))
        for path in paths:
            with self.subTest(path=path):
                before = audit.snapshot(audit.BASE / path)
                try:
                    current = audit.snapshot(audit.ROOT / path)
                except FileNotFoundError:
                    current = None
                self.assertEqual(observations[path], {'baseline_sha256': self.inventory[path],
                    'current_sha256': audit.sha(current) if current is not None else None,
                    'equal': current == before})
        self.assertFalse(observations[audit.SOURCE]['equal'])
        self.assertFalse(observations['src/source-build-manifest.json']['equal'])
        self.assertFalse(observations['scripts/verify-source-aggregate.py']['equal'])
        self.assertEqual(checks['baseline_manifest_guards'], {'sha256': audit.sha(self.manifest),
                         'files': 180, 'native_units': 132, 'native_data_units': 13})
        self.assertEqual(set(checks['new_leaf_paths_absent']), {audit.EIGHT, audit.NINE})
        self.assertIn('external approval', result['unapproved'])
        self.assertTrue(result['required_delta'])

    def test_main_rejects_targeted_baseline_corruption(self):
        leaves = sorted(x for x in self.inventory if x.startswith('src/native/receive/state_leaf_')
                        and x.endswith('.c') and x != audit.SOURCE)
        paths = [audit.SOURCE] + leaves + ['src/source-build-manifest.json', 'scripts/source-build-support.py',
                                          'scripts/verify-curated-source.py', 'scripts/verify-source-aggregate.py']
        read_bytes = Path.read_bytes
        for path in paths:
            target = audit.BASE / path
            def corrupt(instance):
                raw = read_bytes(instance)
                return raw + b'\ncorrupted' if instance == target else raw
            with self.subTest(path=path), mock.patch.object(Path, 'read_bytes', corrupt):
                result = self.run_main()
                self.assertIs(result['passed'], False)
                self.assertEqual(result['reason'], 'baseline pin: ' + path)
                self.assertEqual(result['checks'], {})

    def test_main_rejects_corrupted_inventory_and_prep_captured_bytes(self):
        read_bytes = Path.read_bytes
        for target, reason in ((audit.INV, 'inventory pin'), (audit.PREP, 'prep pin')):
            original = read_bytes(target)
            for corrupted in (original + b'\n', b'not valid input'):
                def capture(instance):
                    raw = read_bytes(instance)
                    return corrupted if instance == target else raw
                with self.subTest(target=target, corrupted=corrupted[:20]):
                    with mock.patch.object(Path, 'read_bytes', capture):
                        result = self.run_main()
                    self.assertEqual(result, {
                        'passed': False, 'optimize': sys.flags.optimize, 'checks': {},
                        'unapproved': ['external approval', 'complete nine-leaf witness and symbol ABI',
                                       'caller relocations', 'live gp', 'manifest and guard delta',
                                       'build flags and mapping'],
                        'reason': reason,
                    })
                    self.assertEqual(read_bytes(target), original)

    def test_replacements(self):
        result = audit.candidate(self.source, self.p)
        self.assertNotEqual(result, self.source)
        for key, label in [('OLD_10408', '10408'), ('OLD', '10402')]:
            old = self.p[key]
            self.fails(label + ' old text count', audit.replace_unique, self.source.replace(old, b'', 1), old, b'x', label)
            self.fails(label + ' old text count', audit.replace_unique, self.source + old, old, b'x', label)
        self.fails('leaf adjacency', audit.candidate, self.source.replace(self.p['BETWEEN'], b'\n', 1), self.p)

    def test_manifest_guards(self):
        audit.manifest_guard(self.manifest, self.support)
        self.fails('manifest exact hash guard', audit.manifest_guard, self.manifest + b' ', self.support)
        self.fails('manifest exact hash guard', audit.manifest_guard, self.manifest, self.support + b"\nif sha(MANIFEST) != '" + audit.sha(self.manifest).encode() + b"':")
        self.fails('manifest exact unit guard', audit.manifest_guard, self.manifest, self.support.replace(b"!= 132", b"!= 133"))
        self.fails('duplicate JSON key: x', audit.strict, b'{"x":1,"x":2}')
        self.fails('invalid JSON constant: NaN', audit.strict, b'{"x":NaN}')

class FilesystemTests(unittest.TestCase):
    def test_snapshot_missing_directory_and_reparse(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            missing = root / 'missing' / 'leaf'
            with self.assertRaises(FileNotFoundError) as caught:
                audit.snapshot(missing)
            self.assertEqual(str(caught.exception), str(missing))
            with self.assertRaises(ValueError) as caught:
                audit.snapshot(root)
            self.assertEqual(str(caught.exception), 'not file: ' + str(root))
            file = root / 'file'
            file.write_bytes(b'contents')
            original = Path.lstat
            def reparse(instance, *args, **kwargs):
                if instance == file:
                    return SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_file_attributes=0x400)
                return original(instance, *args, **kwargs)
            with mock.patch.object(Path, 'lstat', reparse):
                with self.assertRaises(ValueError) as caught:
                    audit.snapshot(file)
                self.assertEqual(str(caught.exception), 'link/reparse: ' + str(file))

    def test_regular_file_parent_raises_not_a_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory) / 'regular_file'
            parent.write_bytes(b'contents')
            leaf = parent / 'leaf'
            original = Path.lstat
            def lstat(instance, *args, **kwargs):
                # Windows may report ENOENT for this path; exercise ENOTDIR explicitly.
                if instance == leaf:
                    raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), str(leaf))
                return original(instance, *args, **kwargs)
            for function in (audit.checked_lstat, audit.snapshot):
                with self.subTest(function=function.__name__), mock.patch.object(Path, 'lstat', lstat):
                    with self.assertRaises(NotADirectoryError) as caught:
                        function(leaf)
                    self.assertEqual(caught.exception.errno, errno.ENOTDIR)
                    self.assertEqual(caught.exception.filename, str(leaf))

    def test_missing_and_dangling_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertIsNone(audit.checked_lstat(root / 'missing' / 'leaf'))
            link = root / 'dangling'
            try:
                os.symlink(root / 'nonexistent', link, target_is_directory=True)
            except OSError as exc:
                if getattr(exc, 'winerror', None) == 1314:
                    self.skipTest('Windows symlink privilege unavailable')
                raise
            for path in (link, link / 'leaf'):
                with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'link/reparse'):
                    audit.checked_lstat(path)

    def test_failure_output_is_not_approved(self):
        output = io.StringIO()
        with mock.patch.object(audit, 'INV', Path('missing-inventory-for-test')), contextlib.redirect_stdout(output):
            self.assertEqual(audit.main(), 1)
        self.assertIs(json.loads(output.getvalue())['passed'], False)

if __name__ == '__main__': unittest.main()
