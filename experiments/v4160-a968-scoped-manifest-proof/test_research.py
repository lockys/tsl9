#!/usr/bin/env python3
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import research as r


def raw(value):
    return json.dumps(value, allow_nan=False).encode()


class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sraw = (r.ROOT / 'src/source-manifest.json').read_bytes()
        cls.braw = (r.ROOT / 'src/source-build-manifest.json').read_bytes()
        cls.praw = (r.ROOT / 'experiments/v4160-a968-manifest-delta-spec/proposal.json').read_bytes()
        cls.expected = r.model(cls.sraw, cls.braw, cls.praw)

    def setUp(self):
        self.s, self.b = copy.deepcopy(self.expected)

    def reject_source(self):
        self.assertEqual(r.matches(raw(self.s), raw(self.b), self.expected), (False, True))

    def test_baseline_pins(self):
        self.assertEqual(r.digest(self.sraw), r.SOURCE_PIN)
        self.assertEqual(r.digest(self.braw), r.BUILD_PIN)
        with self.assertRaisesRegex(ValueError, 'pin mismatch: source baseline'):
            r.model(self.sraw + b' ', self.braw, self.praw)
        with self.assertRaisesRegex(ValueError, 'pin mismatch: build baseline'):
            r.model(self.sraw, self.braw + b' ', self.praw)
        with self.assertRaisesRegex(ValueError, 'pin mismatch: proposal'):
            r.model(self.sraw, self.braw, self.praw + b' ')

    def test_synthetic_format_only(self):
        self.assertEqual(r.matches(raw(self.s), raw(self.b), self.expected), (True, True))
        self.assertEqual(r.matches(self.sraw, self.braw, self.expected), (False, False))

    def test_field(self):
        self.s['files'][0]['sha256'] = '0' * 64
        self.reject_source()

    def test_extra_record(self):
        self.s['files'].append(copy.deepcopy(self.s['files'][0]))
        self.reject_source()

    def test_order(self):
        self.s['files'][0], self.s['files'][1] = self.s['files'][1], self.s['files'][0]
        self.reject_source()

    def test_duplicate_leaf(self):
        self.s['native_units'].append(copy.deepcopy(self.s['native_units'][69]))
        self.reject_source()

    def test_build_ordinary_guard(self):
        self.b['window']['name'] = 'unexpected'
        self.assertEqual(r.matches(raw(self.s), raw(self.b), self.expected), (True, False))

    def test_duplicate_keys_and_nonfinite(self):
        source = raw(self.s)
        for bad in (source.replace(b'{', b'{"schema":0,', 1),
                    source.replace(b'"derived_provenance": {', b'"derived_provenance": {"new":0,', 1)):
            with self.assertRaisesRegex(ValueError, 'duplicate key:'):
                r.matches(bad, raw(self.b), self.expected)
        for bad in (b'{"x":NaN}', b'{"x":1e999}'):
            with self.assertRaisesRegex(ValueError, 'nonfinite number'):
                r.matches(bad, raw(self.b), self.expected)

    def test_types_and_key_order(self):
        self.assertFalse(r.identical(1, True))
        self.assertFalse(r.identical(1, 1.0))
        self.assertTrue(r.identical({'a': 1, 'b': 2}, {'b': 2, 'a': 1}))

    def test_cli_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'experiments/v4160-a968-scoped-manifest-proof/research.py'
            script.parent.mkdir(parents=True)
            shutil.copyfile(Path(r.__file__), script)
            for relative in ('src/source-manifest.json', 'src/source-build-manifest.json',
                             'experiments/v4160-a968-manifest-delta-spec/proposal.json'):
                dest = root / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(r.ROOT / relative, dest)
            s, b = root / 'candidate-source.json', root / 'candidate-build.json'
            s.write_bytes(raw(self.s))
            b.write_bytes(raw(self.b))
            flags = ['-O'] * sys.flags.optimize + ['-B']
            mode = subprocess.run([sys.executable, *flags, '-c', 'import sys; print(sys.flags.optimize)'],
                                  capture_output=True, text=True, check=True)
            self.assertEqual(int(mode.stdout), sys.flags.optimize)

            def run(*args):
                result = subprocess.run([sys.executable, *flags, str(script), *map(str, args)],
                                        capture_output=True, text=True)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 1, output)
                self.assertNotIn('Traceback (most recent call last)', output)
                return output

            self.assertIn('usage: research.py', run())  # Custom usage error, not argparse exit 2.
            self.assertEqual(run(s, b).count('format matches proposal: True'), 2)
            s.write_bytes(self.sraw)
            self.assertIn('format matches proposal: False', run(s, b))
            self.assertIn('FAIL CLOSED', run(root / 'missing', b))
            for bad in (b'{', b'{"x":1,"x":2}', b'{"x":NaN}'):
                s.write_bytes(bad)
                self.assertIn('invalid source JSON:', run(s, b))
                s.write_bytes(raw(self.s))
                b.write_bytes(bad)
                self.assertIn('invalid build JSON:', run(s, b))
                b.write_bytes(raw(self.b))
            baseline = root / 'src/source-manifest.json'
            baseline.write_bytes(self.sraw + b' ')
            self.assertIn('pin mismatch: source baseline', run(s, b))
            baseline.write_bytes(self.sraw)
            candidate = root / 'experiments/v4160-a968-fixture/run/src/source-manifest.json'
            candidate.parent.mkdir(parents=True)
            candidate.write_bytes(raw(self.s))
            self.assertIn('comparison error:', run('--scan'))
            candidate.with_name('source-build-manifest.json').write_bytes(raw(self.b))
            output = run('--scan')
            self.assertIn('source candidates: 1', output)
            self.assertEqual(output.count('format matches proposal: True'), 2)
            candidate.write_bytes(b'{')
            output = run('--scan')
            self.assertIn('comparison error: invalid source JSON:', output)
            self.assertNotIn('invalid build JSON:', output)
            self.assertNotIn('format matches proposal:', output)
            candidate.write_bytes(raw(self.s))
            candidate_build = candidate.with_name('source-build-manifest.json')
            candidate_build.write_bytes(b'{')
            output = run('--scan')
            self.assertIn('comparison error: invalid build JSON:', output)
            self.assertNotIn('invalid source JSON:', output)
            self.assertNotIn('format matches proposal:', output)
            candidate_build.write_bytes(raw(self.b))
            candidate.write_bytes(self.sraw)
            output = run('--scan')
            self.assertIn('format matches proposal: False', output)
            self.assertNotIn('comparison error:', output)
            candidate.unlink()
            self.assertIn('source candidates: 0', run('--scan'))

            # Inject inside compare, preserving the real main entry and sys.exit.
            candidate.write_bytes(raw(self.s))
            original = script.read_text()
            entry = "if __name__ == '__main__':"
            self.assertEqual(original.count(entry), 1)
            for exception in ('RuntimeError', 'TypeError'):
                injected = ("def compare(*args, **kwargs):\n"
                            f"    raise {exception}('unexpected sentinel')\n\n\n")
                script.write_text(original.replace(entry, injected + entry))
                for args in ((s, b), ('--scan',)):
                    with self.subTest(exception=exception, args=args):
                        result = subprocess.run(
                            [sys.executable, *flags, str(script), *map(str, args)],
                            capture_output=True, text=True)
                        output = result.stdout + result.stderr
                        self.assertEqual(result.returncode, 1, output)
                        self.assertNotIn('format matches proposal:', output)
                        self.assertNotIn('comparison error:', output)
                        if exception == 'RuntimeError':
                            self.assertIn('Traceback (most recent call last)', result.stderr)
                            self.assertIn('RuntimeError: unexpected sentinel', result.stderr)
                            self.assertNotIn('FAIL CLOSED', output)
                        else:
                            self.assertIn('FAIL CLOSED: unexpected sentinel', result.stderr)

    def test_existing_pair_not_model(self):
        tree = r.ROOT / 'experiments/v4160-a968-pic-aggregate/run-01/tree/src'
        s = (tree / 'source-manifest.json').read_bytes()
        b = (tree / 'source-build-manifest.json').read_bytes()
        self.assertEqual(r.digest(s), r.SOURCE_PIN)
        self.assertEqual(r.digest(b), '5768e8570541586d2702b3ddb746a718f9a1027847b32ae51842d981be1db5c8')
        self.assertEqual(r.matches(s, b, self.expected), (False, False))


if __name__ == '__main__':
    unittest.main()
