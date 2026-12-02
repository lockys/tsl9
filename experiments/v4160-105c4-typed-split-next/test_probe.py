import json
import os
import subprocess
import sys
import unittest
from unittest import mock
import probe


class FreshExperiment(unittest.TestCase):
    def test_fresh_paired_compiles_and_controls(self):
        result = probe.run()
        self.assertTrue(result['passed'])
        self.assertEqual(set(result['modes']), {'c', 'cpp'})
        for mode in result['modes'].values():
            self.assertEqual(mode['target_hex'], '034535007115133515008280')
            self.assertNotEqual(mode['target_hex'], mode['negative_target_hex'])
            self.assertTrue(mode['relocation_mutant_rejected'])
            self.assertNotEqual(mode['conflict_exit'], 0)
            self.assertTrue(mode['predicate_mutant_rejected'])
            self.assertTrue(mode['byte_mutant_rejected'])
            self.assertEqual(set(mode['object_sha256']), {'original', 'old', 'typed', 'leaf', 'negative'})
            self.assertTrue(all(len(h) == 64 for h in mode['object_sha256'].values()))
            self.assertTrue(all(c['equal'] for c in mode['comparisons'].values()))
            self.assertTrue(mode['symbol_projection_equal'])
            self.assertTrue(mode['relocation_projection_equal'])

    def test_handoff_identity_order_profile_and_lifetime(self):
        owners, leaves, calls = [], [], []
        original_owners, original_leaf = probe.accept_owners, probe.accept_leaf

        def check_owners(raw):
            result = original_owners(raw)
            owners.append((raw['original'], raw['typed']))
            return result

        def check_leaf(raw, ref):
            result = original_leaf(raw, ref)
            leaves.append(raw)
            return result

        def observe(mode, original, typed, leaf):
            self.assertEqual(len(owners), 2)
            self.assertEqual(len(leaves), 2)
            index = len(calls)
            self.assertEqual(mode, ('c', 'cpp')[index])
            self.assertIs(original, owners[index][0])
            self.assertIs(typed, owners[index][1])
            self.assertIs(leaf, leaves[index])
            for value in (original, typed, leaf):
                self.assertIs(type(value), bytes)
                with self.assertRaises(TypeError):
                    value[0] = 0
            calls.append((mode, original, typed, leaf))

        with mock.patch.object(probe, 'accept_owners', side_effect=check_owners), mock.patch.object(probe, 'accept_leaf', side_effect=check_leaf):
            report = probe.run(observe)
        for mode, original, typed, leaf in calls:
            item = report['modes'][mode]
            self.assertEqual(item['handoff_sha256'], {name: probe.fresh.digest(value) for name, value in zip(('original', 'typed', 'leaf'), (original, typed, leaf))})
            self.assertEqual(item['handoff_sha256'], {name: item['object_sha256'][name] for name in ('original', 'typed', 'leaf')})
            for command in item['commands'].values():
                argv = command['argv']
                self.assertEqual([argv[i + 1] for i, arg in enumerate(argv[:-1]) if arg == '-x'], ['c' if mode == 'c' else 'c++'])
                self.assertEqual([arg for arg in argv if arg.startswith('-std=')], ['-std=c11' if mode == 'c' else '-std=c++17'])
            self.assertIn('-nostdinc', item['profile']['include_flags'])
            self.assertEqual(item['profile']['leaf_flags'], ['-Dleaf=' + probe.NAME])
            self.assertFalse(probe.Path(item['profile']['include_flags'][-1]).exists())
        self.assertEqual(len(calls), 2)

    def test_handoff_failure_propagates_and_stops(self):
        calls = []
        def fail(mode, *objects):
            calls.append(mode)
            raise RuntimeError('observer failure')
        with self.assertRaisesRegex(RuntimeError, 'observer failure'):
            probe.run(fail)
        self.assertEqual(calls, ['c'])

    def test_failed_check_prevents_handoff(self):
        calls = []
        with mock.patch.object(probe, 'accept_owners', side_effect=ValueError('injected validation failure')):
            with self.assertRaisesRegex(ValueError, 'injected validation failure'):
                probe.run(lambda *args: calls.append(args))
        self.assertEqual(calls, [])

    def test_mutation_rejection_requires_expected_exception_and_reason(self):
        def fail(exc):
            raise exc
        self.assertTrue(probe.rejected(fail, 'expected', ValueError('expected')))
        self.assertFalse(probe.rejected(lambda: None, 'expected'))
        with self.assertRaisesRegex(ValueError, 'wrong'):
            probe.rejected(fail, 'expected', ValueError('wrong'))
        with self.assertRaisesRegex(RuntimeError, 'unexpected'):
            probe.rejected(fail, 'expected', RuntimeError('unexpected'))

    def test_late_failures_prevent_handoff(self):
        for scenario in ('cpp_owner', 'cpp_leaf', 'input_recheck'):
            with self.subTest(scenario=scenario):
                calls = []
                original_owners, original_leaf, original_load = probe.accept_owners, probe.accept_leaf, probe.load
                counts = {'owners': 0, 'leaf': 0}
                def owners(raw):
                    counts['owners'] += 1
                    if scenario == 'cpp_owner' and counts['owners'] == 4:
                        raise ValueError('late failure')
                    return original_owners(raw)
                def leaf(raw, ref):
                    counts['leaf'] += 1
                    if scenario == 'cpp_leaf' and counts['leaf'] == 3:
                        raise ValueError('late failure')
                    return original_leaf(raw, ref)
                def load(name, path):
                    module = original_load(name, path)
                    if name == 'fresh' and scenario == 'input_recheck':
                        original_require = module.require
                        def require(condition, message):
                            if message == 'input changed':
                                raise ValueError('late failure')
                            return original_require(condition, message)
                        module.require = require
                    return module
                with mock.patch.object(probe, 'accept_owners', side_effect=owners), mock.patch.object(probe, 'accept_leaf', side_effect=leaf), mock.patch.object(probe, 'load', side_effect=load):
                    with self.assertRaisesRegex(ValueError, 'late failure'):
                        probe.run(lambda *args: calls.append(args))
                self.assertEqual(calls, [])

    def test_failures_are_structured_and_exit_nonzero(self):
        # Exercise the real CLI entry point in a child process, with injected faults.
        script = r'''
import sys
from unittest import mock
import probe
scenario = sys.argv[1]
original_load = probe.load
def load(name, path):
    if scenario == 'helper' and name == 'decoder':
        raise ImportError('injected helper failure')
    module = original_load(name, path)
    if name == 'fresh':
        if scenario == 'pin': module.SRC_HASH = 'invalid'
        if scenario == 'dependency': module.parse_depfile = lambda text: ('unit.o', ['unexpected'])
        if scenario == 'comparison': module.split_compare = lambda *args: {'equal': False}
    if name == 'decoder' and scenario == 'malformed':
        original_decode = module.decode
        def decode(data): return original_decode(b'not an ELF object')
        module.decode = decode
    return module
probe.load = load
if scenario == 'cpp_validation':
    original_owners = probe.accept_owners
    count = [0]
    def owners(raw):
        count[0] += 1
        if count[0] == 4: raise ValueError('injected cpp failure')
        return original_owners(raw)
    probe.accept_owners = owners
if scenario == 'compiler':
    probe.subprocess.run = lambda *a, **k: mock.Mock(returncode=1, stderr=b'injected compiler failure')
sys.exit(probe.main())
'''
        expected = {'helper': ('helper_load', None), 'pin': ('input_pins', None), 'compiler': ('compile_original', 'c'), 'dependency': ('dependencies_original', 'c'), 'malformed': ('owner_validation', 'c'), 'comparison': ('owner_validation', 'c'), 'cpp_validation': ('owner_validation', 'cpp')}
        for scenario, (stage, mode) in expected.items():
            with self.subTest(scenario=scenario):
                command = [sys.executable, '-B']
                if sys.flags.optimize:
                    command.append('-O')
                command += ['-c', script, scenario]
                env = dict(os.environ, PYTHONPATH=str(probe.Path(probe.__file__).parent))
                result = subprocess.run(command, capture_output=True, text=True, env=env, timeout=180)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                report = json.loads(result.stdout)
                self.assertFalse(report['passed'])
                self.assertEqual(report['error']['stage'], stage)
                self.assertEqual(report['error']['mode'], mode)
                self.assertTrue(report['error']['type'])
                self.assertTrue(report['error']['message'])
                self.assertEqual(set(report['modes']), {'c'} if scenario == 'cpp_validation' else set())
                if scenario == 'cpp_validation':
                    self.assertTrue(report['modes']['c']['target_checks_passed'])
                self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
