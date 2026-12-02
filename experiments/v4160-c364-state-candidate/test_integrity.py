#!/usr/bin/env python3
"""Adversarial checks of the candidate runner, entirely offline and disposable."""
import contextlib
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import py_compile
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
def load_runner(path):
    # Compile the actual source bytes, never a timestamp-matched bytecode cache.
    raw = path.read_bytes()
    spec = importlib.util.spec_from_file_location('candidate_runner', path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


r = load_runner(HERE / 'test.py')


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.ep = r.EVIDENCE / 'evidence.py'
        self.tp = r.EVIDENCE / 'test_evidence.py'
        self.raw = r.verified_bytes(self.ep, r.PIN)
        self.tests = r.verified_bytes(self.tp, r.TEST_PIN)

    def execute(self, tests=None):
        e = r.source(self.ep, '_evidence_verified', self.raw)
        with contextlib.redirect_stdout(io.StringIO()):
            r.evidence_tests(e, self.raw, self.tests if tests is None else tests,
                             self.ep, self.tp)
        return e

    def test_pins_reject_mutations(self):
        for path, pin in ((self.ep, r.PIN), (self.tp, r.TEST_PIN)):
            original = Path.read_bytes
            def corrupt(p):
                data = original(p)
                return data + b'\n' if p == path else data
            with patch.object(Path, 'read_bytes', corrupt):
                with self.assertRaisesRegex(RuntimeError, 'source hash mismatch'):
                    r.verified_bytes(path, pin)

    def test_empty_suite_and_silent_skipped_call(self):
        # Re-pin in-memory mutations to isolate execution accounting from hashing.
        mutations = [
            (b'TESTS = (real_pin_and_window,', b'TESTS = ()\nIGNORED = (real_pin_and_window,'),
            (b'        test()\n', b"        if test.__name__ != 'bad_pin': test()\n"),
            (b'        test()\n', b'        test(); test()\n'),
        ]
        for old, new in mutations:
            self.assertEqual(self.tests.count(old), 1)
            mutated = self.tests.replace(old, new)
            pin = hashlib.sha256(mutated).hexdigest()
            self.assertNotEqual(pin, r.TEST_PIN)
            original = Path.read_bytes
            with patch.object(Path, 'read_bytes', lambda p: mutated if p == self.tp else original(p)):
                verified_mutation = r.verified_bytes(self.tp, pin)
            with self.subTest(mutation=new), self.assertRaises((RuntimeError, ValueError)):
                self.execute(verified_mutation)

    def test_read_hijack_after_verification(self):
        original = Path.read_bytes
        reads = []
        def hijack(p):
            if p == self.ep:
                reads.append(p)
                return self.raw if len(reads) == 1 else b'raise RuntimeError("hijacked read")\n'
            return original(p)
        with patch.object(Path, 'read_bytes', hijack):
            raw = r.verified_bytes(self.ep, r.PIN)
            e = r.source(self.ep, '_evidence_verified', raw)
            with contextlib.redirect_stdout(io.StringIO()):
                r.evidence_tests(e, raw, self.tests, self.ep, self.tp)
        self.assertEqual(len(reads), 1)

    def test_call_hijack_and_module_cache(self):
        # A pre-populated sys.modules entry must neither run nor replace e.
        sentinel = object()
        with patch.dict(sys.modules, {'evidence': sentinel}):
            e = self.execute()
            self.assertIs(sys.modules['evidence'], sentinel)
            self.assertIsNot(e, sentinel)
        # A forged same-named call is not the pinned test function.
        old = b'        test()\n'
        new = b"        (lambda: None)() if test.__name__ == 'bad_pin' else test()\n"
        self.assertEqual(self.tests.count(old), 1)
        with self.assertRaisesRegex(RuntimeError, 'not executed exactly once'):
            self.execute(self.tests.replace(old, new))

    def test_runner_loader_rejects_timestamp_bytecode(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(sys, 'pycache_prefix', None):
            path = Path(directory) / 'test.py'
            source = (HERE / 'test.py').read_bytes()
            old = source + b'\nRUNNER_CACHE_PROBE = "evil"\n'
            new = source + b'\nRUNNER_CACHE_PROBE = "safe"\n'
            self.assertEqual(len(old), len(new))
            path.write_bytes(old)
            os.utime(path, (1000000000, 1000000000))
            optimization = str(sys.flags.optimize) if sys.flags.optimize else ''
            cache = Path(importlib.util.cache_from_source(str(path), optimization=optimization))
            py_compile.compile(str(path), cfile=str(cache), doraise=True,
                               optimize=sys.flags.optimize,
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            path.write_bytes(new)
            os.utime(path, (1000000000, 1000000000))
            spec = importlib.util.spec_from_file_location('_runner_cache_control', path)
            control = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(control)
            self.assertEqual(control.RUNNER_CACHE_PROBE, 'evil')
            actual = load_runner(path)
            self.assertEqual(actual.RUNNER_CACHE_PROBE, 'safe')

    def test_timestamp_bytecode_cache_is_not_executed(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(sys, 'pycache_prefix', None):
            path = Path(directory) / 'probe.py'
            old, new = b'value = "evil"\n', b'value = "safe"\n'
            path.write_bytes(old)
            os.utime(path, (1000000000, 1000000000))
            optimization = str(sys.flags.optimize) if sys.flags.optimize else ''
            cache = Path(importlib.util.cache_from_source(str(path), optimization=optimization))
            py_compile.compile(str(path), cfile=str(cache), doraise=True,
                               optimize=sys.flags.optimize,
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            path.write_bytes(new)
            os.utime(path, (1000000000, 1000000000))
            s = importlib.util.spec_from_file_location('_cache_control', path)
            control = importlib.util.module_from_spec(s)
            s.loader.exec_module(control)
            self.assertEqual(control.value, 'evil')
            raw = r.verified_bytes(path, hashlib.sha256(new).hexdigest())
            actual = r.source(path, '_cache_safe', raw)
            self.assertEqual(actual.value, 'safe')


if __name__ == '__main__':
    unittest.main(verbosity=2)
