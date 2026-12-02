#!/usr/bin/env python3
"""Fail-closed and byte-preserving patch regression tests; no firmware execution."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('build_probe', HERE / 'probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

class Disabled(unittest.TestCase):
    def test_no_child_or_output(self):
        for name in ('run-normal-01', 'never-create-disabled-test'):
            with self.subTest(name=name), mock.patch.object(sys, 'argv', ['probe', '--out', str(HERE / name)]), \
                 mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('child started')), \
                 mock.patch.object(probe, 'load', side_effect=AssertionError('dependency loaded')), \
                 contextlib.redirect_stdout(io.StringIO()) as out, \
                 contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(probe.main(), 1)
                self.assertEqual(out.getvalue(), '')
                report = json.loads(err.getvalue())
                self.assertIs(report['passed'], False)
                self.assertIn('disabled', report['error'])
        self.assertFalse((HERE / 'never-create-disabled-test').exists())

    def test_actual_manifest_roundtrip_has_no_spurious_changes(self):
        path = probe.ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree/src/source-build-manifest.json'
        raw = path.read_bytes()
        newline = '\r\n' if b'\r\n' in raw else '\n'
        encoded = (json.dumps(json.loads(raw), indent=2) + '\n').replace('\n', newline).encode()
        self.assertEqual(encoded, raw)

    def test_patch_replays_bytes_and_new_leaf(self):
        old = {'manifest.json': b'{\r\n  "files": []\r\n}\r\n', 'source.c': b'old\r\n',
               'empty': b'', 'filled': b'one\ntwo\n', 'unchanged_empty': b'',
               'positions': b'a\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk\n'}
        new = {'manifest.json': b'{\r\n  "files": ["nine_leaf.c"]\r\n}\r\n',
               'source.c': b'new\r\n', 'nine_leaf.c': b'int leaf;\r\n',
               'empty': b'now filled\n', 'filled': b'', 'unchanged_empty': b'', 'new_empty': b'',
               'positions': b'A\nb\nc\nd\ne\nf\ng\nh\ni\nj\nK\n'}
        patch = probe.make_patch(old, new)
        self.assertIn(b'--- /dev/null', patch)
        self.assertNotIn(b'-{\r\n', patch)  # unchanged manifest lines stay context
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, data in old.items():
                (root / name).write_bytes(data)
            result = subprocess.run(['git', '-c', 'core.autocrlf=false', 'apply', '-p1', '-'], cwd=root, input=patch, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            observed = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
            expected = {name: hashlib.sha256(data).hexdigest() for name, data in new.items()}
            self.assertEqual(observed, expected)

    def test_missing_final_lf_rejected_exactly(self):
        for side in ('old', 'new'):
            for data in (b'x', b'x\r', b'line\nlast', b'line\r\nlast'):
                with self.subTest(side=side, data=data):
                    old, new = {'a': b'good\n'}, {'a': b'good\n'}
                    (old if side == 'old' else new)['a'] = data
                    with self.assertRaises(ValueError) as error:
                        probe.make_patch(old, new)
                    self.assertEqual(str(error.exception), f'{side} file lacks final LF: a')
        with self.assertRaises(ValueError) as error:
            probe.make_patch({'unused': b'bad'}, {})
        self.assertEqual(str(error.exception), 'old file lacks final LF: unused')
        self.assertEqual(probe.make_patch({'empty': b''}, {'empty': b''}), b'')

    def test_unsafe_content_and_paths_rejected(self):
        for side in ('old', 'new'):
            for data in (b'a\rb\n', b'\0\n', b'\xff\n', b'\xc3\n'):
                with self.subTest(side=side, data=data):
                    old, new = {'a': b'ok\n'}, {'a': b'ok\n'}
                    (old if side == 'old' else new)['a'] = data
                    with self.assertRaises(ValueError):
                        probe.make_patch(old, new)
            for name in ('a\tb', '../a', 'a/../b', 'a\\b', '/a', 'a//b',
                         'a/./b', 'a/', '-a', 'a/-b', 'a b', 'é',
                         '.git/config', 'CON', 'con.txt', 'LPT1.c', 'a.', '...'):
                with self.subTest(side=side, name=name):
                    with self.assertRaisesRegex(ValueError, 'unsafe path'):
                        probe.make_patch({name: b'ok\n'} if side == 'old' else {},
                                         {name: b'ok\n'} if side == 'new' else {})

    def test_new_file_conflict_does_not_overwrite(self):
        for content in (b'new\n', b''):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                existing = root / 'new_file'
                existing.write_bytes(b'existing\n')
                patch = probe.make_patch({}, {'new_file': content})
                result = subprocess.run(['git', '-c', 'core.autocrlf=false', 'apply', '-p1', '-'],
                                        cwd=root, input=patch, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(existing.read_bytes(), b'existing\n')

    def test_load_executes_only_verified_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'dependency.py'
            path.write_bytes(b'raise RuntimeError("unverified file executed")\n')
            verified = b'value = 42\n'
            with mock.patch.object(Path, 'read_bytes', return_value=verified) as read:
                module = probe.load(path, probe.sha(verified), 'synthetic_dependency')
            read.assert_called_once_with()
            self.assertEqual(module.value, 42)
            self.assertEqual(module.__file__, str(path))
            with mock.patch.object(Path, 'read_bytes', return_value=verified), \
                 mock.patch('builtins.exec', side_effect=AssertionError('exec called')):
                with self.assertRaises(ValueError) as error:
                    probe.load(path, '0' * 64, 'synthetic_dependency')
            self.assertEqual(str(error.exception), 'dependency pin mismatch: ' + str(path))

if __name__ == '__main__':
    unittest.main()
