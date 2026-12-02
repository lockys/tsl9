#!/usr/bin/env python3
"""Isolated in-memory input mutations; never modify the real dependencies."""
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import py_compile
import subprocess
import sys
import tempfile
import types
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent

def load_source(path, name):
    data = path.read_bytes()
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    previous = sys.modules.get(name)
    sys.modules[name] = mod
    try:
        exec(compile(data, str(path), 'exec'), mod.__dict__)
    except BaseException:
        if previous is None: sys.modules.pop(name, None)
        else: sys.modules[name] = previous
        raise
    return mod

real = load_source(HERE/'test_real.py', 'b0b0_test_real_source')


class Pins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads(real.checked(real.ROOT/'experiments/tsl9-original-layout/spec-v28.json', '57b38f3be6c287b2b3ec71d9e384c124b14a7e0e3d722cb4373899a1dc9bb8d0'))

    def test_each_required_pin_missing(self):
        for rel in real.DERIVE_SIZES:
            with self.subTest(path=rel):
                cfg = copy.deepcopy(self.cfg)
                del cfg['pins'][rel]
                with self.assertRaisesRegex(ValueError, 'missing derive dependency pin'):
                    real.derive_inputs(cfg, lambda p: p.read_bytes())

    def test_each_equivalent_json_bytes_rejected(self):
        for rel in real.DERIVE_SIZES:
            with self.subTest(path=rel):
                path = real.ROOT/rel
                original = path.read_bytes()
                changed = original.replace(b'  ', b' \t', 1)
                self.assertNotEqual(original, changed)
                self.assertEqual(len(original), len(changed))
                self.assertEqual(json.loads(original), json.loads(changed))
                def read(p): return changed if p == path else p.read_bytes()
                with self.assertRaisesRegex(ValueError, 'pinned size/hash mismatch'):
                    real.derive_inputs(self.cfg, read)
                with self.assertRaisesRegex(ValueError, 'pinned size/hash mismatch'):
                    real.guard_env(read)

    def test_snapshot_is_used_by_derive(self):
        calls = {}
        def read(p):
            calls[p] = calls.get(p, 0) + 1
            if calls[p] != 1: raise AssertionError('reread: '+str(p))
            return p.read_bytes()
        _, env = real.guard_env(read)
        with self.assertRaisesRegex(ValueError, 'All2865 code and13 data owners'):
            env['derive'](types.SimpleNamespace(symbols=[]))
        for rel in real.DERIVE_SIZES:
            self.assertEqual(calls[real.ROOT/rel], 1)
        with self.assertRaisesRegex(ValueError, 'unverified guard dependency'):
            env['ROOT']/'not-pinned.json'

    def test_prototype_stale_old_and_new_sources(self):
        path = real.HERE/'guard_prototype.py'
        good = path.read_bytes()
        old = b"    if not ok:raise ValueError(label)"
        bad = good.replace(old, b"    return  # malicious stale source", 1)
        self.assertNotEqual(good, bad)
        for first, second, should_load in ((good, bad, True), (bad, good, False)):
            with self.subTest(first_valid=should_load):
                seen = []
                def read(p):
                    if p == path:
                        seen.append(p)
                        return first if len(seen)==1 else second
                    return p.read_bytes()
                if should_load:
                    _, env = real.guard_env(read)
                    with self.assertRaisesRegex(ValueError, 'checked function'):
                        env['need'](False, 'checked function')
                else:
                    with self.assertRaisesRegex(ValueError, 'prototype delta mismatch'):
                        real.guard_env(read)
                self.assertEqual(len(seen), 1)

    def test_timestamp_pyc_cannot_override_source(self):
        with tempfile.TemporaryDirectory(dir=HERE, prefix='.tmp-pyc-') as d:
            path = Path(d)/'fixture.py'
            path.write_bytes(b'value = 1\n')
            stamp = 1600000000
            os.utime(path, (stamp, stamp))
            py_compile.compile(str(path), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            path.write_bytes(b'value = 2\n')  # same length and timestamp: pyc remains valid
            os.utime(path, (stamp, stamp))
            spec = importlib.util.spec_from_file_location('stale_control', path)
            stale = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(stale)
            self.assertEqual(stale.value, 1)  # prove normal import really trusts this pyc
            name = 'fresh_source_control'
            try:
                fresh = load_source(path, name)
                self.assertEqual(fresh.value, 2)
                self.assertIs(sys.modules[name], fresh)
                self.assertEqual(fresh.__name__, name)
            finally:
                sys.modules.pop(name, None)

    def check_cli_mutations(self, filename, class_name, names):
        source = (HERE/filename).read_text(encoding='utf-8')
        split = source.rfind('\nif __name__')
        self.assertGreater(split, 0)
        # Preserve the actual CLI/main and result logic, replacing only test bodies
        # so each negative is fast and cannot run the heavy real-tool setup.
        setup = (f'\n{class_name}.setUpClass = classmethod(lambda cls: None)\n'
                 f'for _name in {names!r}: setattr({class_name}, _name, lambda self: None)\n')
        cases = [
            ('full', '', [], 0, len(names)),
            ('empty', '', ['-k', 'no_such_test_987654'], 1, 0),
            ('single', '', [class_name+'.'+names[0]], 1, 1),
            ('duplicate', '', [class_name+'.'+names[0]]*len(names), 1, len(names)),
            ('injected', 'class Injected(unittest.TestCase):\n    def test_injected(self): pass\n', [class_name+'.'+n for n in names[:-1]]+['Injected.test_injected'], 1, len(names)),
            ('skip', f'{class_name}.{names[0]} = unittest.skip("injected skip")({class_name}.{names[0]})\n', [], 1, len(names)),
            ('xfail', f'def _fail(self): raise AssertionError("injected")\n{class_name}.{names[0]} = unittest.expectedFailure(_fail)\n', [], 1, len(names)),
            ('xpass', f'{class_name}.{names[0]} = unittest.expectedFailure({class_name}.{names[0]})\n', [], 1, len(names)),
        ]
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.py', prefix='.tmp-cli-', dir=HERE, delete=False) as f:
            path = Path(f.name)
        try:
            for label, mutation, args, code, count in cases:
                with self.subTest(file=filename, case=label):
                    path.write_text(source[:split]+setup+mutation+source[split:], encoding='utf-8')
                    p = subprocess.run([sys.executable, '-B', '-O', str(path), *args], capture_output=True, text=True, timeout=120)
                    self.assertEqual(p.returncode, code, p.stdout+p.stderr)
                    self.assertIn(f'Ran {count} test', p.stderr)
        finally:
            path.unlink()

    def test_real_cli_identity_mutations(self):
        self.check_cli_mutations('test_real.py', 'Real', [s.rsplit('.', 1)[1] for s in real.real_ids()])

    def test_pins_cli_identity_mutations(self):
        self.check_cli_mutations('test_pins.py', 'Pins', [s.rsplit('.', 1)[1] for s in pin_ids()])

    def test_upstream_identity_multisets(self):
        suites = load_source(HERE/'test_suites.py', 'b0b0_test_suites_source')
        for name, ids in suites.EXPECTED.items():
            with self.subTest(suite=name):
                def run(selected):
                    class Case(unittest.TestCase):
                        def runTest(self): pass
                        def id(self): return self.identity
                    tests = []
                    for identity in selected:
                        test = Case(); test.identity = identity; tests.append(test)
                    return unittest.TextTestRunner(stream=io.StringIO(), resultclass=real.IdentityResult).run(unittest.TestSuite(tests))
                self.assertTrue(real.suite_ok(run(ids), ids))
                self.assertFalse(real.suite_ok(run(ids[:-1]+ids[:1]), ids))
                self.assertFalse(real.suite_ok(run(ids[:-1]+['injected.test']), ids))
                self.assertFalse(real.suite_ok(run([]), ids))
                self.assertFalse(real.suite_ok(run(ids[:1]), ids))
        source = (HERE/'test_suites.py').read_text(encoding='utf-8')
        line = '        result=unittest.TextTestRunner(verbosity=2, resultclass=integrity.IdentityResult).run(unittest.defaultTestLoader.loadTestsFromModule(m))'
        self.assertEqual(source.count(line), 1)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.py', prefix='.tmp-suites-', dir=HERE, delete=False) as f:
            path = Path(f.name)
        try:
            for name, ids in suites.EXPECTED.items():
                for label, replacement in [('duplicate', 'cases[0]'), ('injected', 'unittest.FunctionTestCase(lambda: None)')]:
                    with self.subTest(cli_suite=name, case=label):
                        mutation = ("        suite=unittest.defaultTestLoader.loadTestsFromModule(m)\n"
                                    f"        if name=={name!r}:\n"
                                    "            cases=list(next(iter(suite)))\n"
                                    f"            suite=unittest.TestSuite(cases[:-1]+[{replacement}])\n"
                                    "        result=unittest.TextTestRunner(verbosity=2, resultclass=integrity.IdentityResult).run(suite)")
                        path.write_text(source.replace(line, mutation), encoding='utf-8')
                        p = subprocess.run([sys.executable, '-B', '-O', str(path)], capture_output=True, text=True, timeout=120)
                        self.assertEqual(p.returncode, 1, p.stdout+p.stderr)
                        self.assertIn(f'{name} tests: {len(ids)} skipped: 0', p.stdout)
                        self.assertIn('OK', p.stderr)
        finally:
            path.unlink()

def pin_ids():
    return [f'__main__.Pins.{name}' for name in (
        'test_each_required_pin_missing', 'test_each_equivalent_json_bytes_rejected',
        'test_snapshot_is_used_by_derive', 'test_prototype_stale_old_and_new_sources',
        'test_timestamp_pyc_cannot_override_source', 'test_real_cli_identity_mutations',
        'test_pins_cli_identity_mutations', 'test_upstream_identity_multisets')]

def main():
    runner = unittest.TextTestRunner(verbosity=2, resultclass=real.IdentityResult)
    result = unittest.main(testRunner=runner, exit=False).result
    return 0 if real.suite_ok(result, pin_ids()) else 1

if __name__ == '__main__': sys.exit(main())
