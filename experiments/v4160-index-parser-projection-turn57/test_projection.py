import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import projection as p


class ProjectionTests(unittest.TestCase):
    def test_strict_diff(self):
        original = {'x': b'\xef\xbb\xbffirst\r\nsecond\r\ntail\r\n'}
        good = b'--- a/x\n+++ b/x\n@@ -1,2 +1,2 @@\n \xef\xbb\xbffirst\r\n-second\r\n+new\r\n'
        self.assertEqual(p.apply(good, original)['x'], b'\xef\xbb\xbffirst\r\nnew\r\ntail\r\n')
        for bad in (good.replace(b'second\r\n', b'second\n'), good + good,
                    good.replace(b'+1,2', b'+2,2'), good + b'junk\n', b''):
            with self.assertRaises(ValueError):
                p.apply(bad, original)

    def test_fail_closed(self):
        paths = {'helper': 'helper', 'proposal.patch': 'patch', **{n: n for n in p.NAMES}}
        values = {n: b'original' for n in paths}
        values['patch'] = b'patch'
        values['helper'] = b'helper'
        pins = {n: p.sha(b'original') for n in p.NAMES}
        projected = {n: p.sha(b'candidate') for n in p.NAMES}
        for mode in ('ok', 'drift', 'missing', 'patch', 'projection', 'unknown', 'args'):
            calls = []
            def read(name):
                calls.append(name)
                if mode == 'missing' and name == p.NAMES[0]:
                    raise OSError('secret')
                if mode == 'drift' and len(calls) > len(paths) and name == 'helper':
                    return b'drift'
                return values[name]
            def apply(*unused):
                if mode == 'patch':
                    raise ValueError('secret')
                return {n: b'candidate' if mode != 'projection' else b'injected' for n in p.NAMES}
            with self.subTest(mode=mode), patch.object(p, 'read', side_effect=read), \
                 patch.object(p, 'apply', side_effect=apply), patch.object(p, 'PINS', pins), \
                 patch.object(p, 'PROJECTED', projected), patch.object(p, 'PATCH_SHA256', p.sha(b'patch')):
                supplied = dict(paths, unexpected='extra') if mode == 'unknown' else paths
                result = p.check(supplied, ['secret'] if mode == 'args' else ())
                self.assertEqual(result['local_apply'], mode == 'ok')
                self.assertFalse(result['global_passed'])
                if mode != 'ok':
                    self.assertEqual(result, {'passed': False, 'global_passed': False, 'local_apply': False})
                    self.assertNotIn('secret', json.dumps(result))

    def test_cli_both_modes(self):
        script = str(Path(p.__file__).resolve())
        for opt in ([], ['-O']):
            for args in ([], ['secret']):
                r = subprocess.run([sys.executable, '-I', '-B', *opt, script, *args], capture_output=True, text=True)
                self.assertEqual(r.returncode, 1 if args else 0)
                self.assertEqual(r.stderr, '')
                result = json.loads(r.stdout)
                self.assertFalse(result['global_passed'])
                self.assertEqual(result['local_apply'], not args)
                if args:
                    self.assertNotIn('projection', result)
                    self.assertNotIn('secret', r.stdout)
                else:
                    self.assertEqual(set(result['projection']), set(p.NAMES))


class RealFailureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patch_path = self.root / 'proposal.patch'
        self.originals = {n: b'old\n' for n in p.NAMES}
        self.candidates = {n: b'new\n' for n in p.NAMES}
        self.diff = b''.join(
            b'--- a/' + n.encode() + b'\n+++ b/' + n.encode()
            + b'\n@@ -1 +1 @@\n-old\n+new\n' for n in p.NAMES)
        self.patch_path.write_bytes(self.diff)
        for n, data in self.originals.items():
            path = self.root / n
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        for name, value in (('ROOT', self.root), ('PATCH', self.patch_path),
                            ('PINS', {n: p.sha(v) for n, v in self.originals.items()}),
                            ('PROJECTED', {n: p.sha(v) for n, v in self.candidates.items()}),
                            ('PATCH_SHA256', p.sha(self.diff))):
            patcher = patch.object(p, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        argv = patch.object(sys, 'argv', ['projection.py'])
        argv.start()
        self.addCleanup(argv.stop)

    def run_main(self):
        output = io.StringIO()
        with redirect_stdout(output):
            status = p.main()
        return status, json.loads(output.getvalue())

    def assert_failure(self):
        status, result = self.run_main()
        self.assertEqual(status, 1)
        self.assertEqual(result, {'passed': False, 'global_passed': False, 'local_apply': False})
        self.assertNotIn('projection', result)

    def test_patch_hash_mismatch(self):
        self.assertEqual(self.run_main()[0], 0)
        self.patch_path.write_bytes(self.diff + b'changed\n')
        with patch.object(p, 'apply', wraps=p.apply) as apply:
            self.assert_failure()
            apply.assert_not_called()

    def test_original_input_pin_mismatch(self):
        self.assertEqual(self.run_main()[0], 0)
        (self.root / p.NAMES[0]).write_bytes(b'changed\n')
        with patch.object(p, 'apply', wraps=p.apply) as apply:
            self.assert_failure()
            apply.assert_not_called()

    def test_invalid_projected_utf8(self):
        self.assertEqual(self.run_main()[0], 0)
        invalid_diff = self.diff.replace(b'+new\n', b'+\xff\n', 1)
        self.patch_path.write_bytes(invalid_diff)
        candidates = dict(self.candidates, **{p.NAMES[0]: b'\xff\n'})
        with patch.object(p, 'PATCH_SHA256', p.sha(invalid_diff)), \
             patch.object(p, 'PROJECTED', {n: p.sha(v) for n, v in candidates.items()}), \
             patch.object(p, 'apply', wraps=p.apply) as apply:
            self.assert_failure()
            apply.assert_called_once()


if __name__ == '__main__':
    unittest.main()
