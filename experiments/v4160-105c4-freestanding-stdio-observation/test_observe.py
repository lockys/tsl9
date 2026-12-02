import copy
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import observe


class ObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = observe.snapshot()
        cls.flags = observe.checked_flags(cls.snap)

    def test_snapshot_mutations_rejected(self):
        for name in ('receipt', 'source', 'header', 'clang'):
            with self.subTest(name=name):
                changed = dict(self.snap)
                pins = dict(observe.PINS)
                if name == 'clang':
                    pins[name] = '0' * 64
                else:
                    changed[name] += b'\n#include <unexpected.h>\n'
                with mock.patch.object(observe, 'PINS', pins), mock.patch.object(observe.subprocess, 'run') as run:
                    result = observe.observe(changed)
                self.assertFalse(result['passed'])
                self.assertEqual(result['status'], 'stopped')
                self.assertEqual(result['error'], 'clang pre hash mismatch' if name == 'clang' else name + ' snapshot hash mismatch')
                run.assert_not_called()

    def test_exact_receipt_flags(self):
        receipt = json.loads(self.snap['receipt'])
        for mode in ('c', 'cpp'):
            argv = receipt['modes'][mode]['commands'][0]['argv']
            source = argv[argv.index('-c') + 1]
            removed = {0, argv.index('-c'), argv.index('-c') + 1}
            for opt in ('-o', '-MF', '-MT'):
                if opt in argv:
                    idx = argv.index(opt)
                    removed.update((idx, idx + 1))
            self.assertTrue(source.endswith('feature_state_records.v1.c'))
            self.assertEqual(self.flags[mode], [arg for i, arg in enumerate(argv) if i not in removed])
            self.assertIn('-Oz', self.flags[mode])

    def test_macro_empty_and_duplicates(self):
        self.assertEqual(observe.macros('#define EMPTY\n#define __STDC_HOSTED__ 0\n'), {'EMPTY': '', '__STDC_HOSTED__': '0'})
        with self.assertRaisesRegex(ValueError, 'duplicate macro definition: EMPTY'):
            observe.macros('#define EMPTY\n#define EMPTY 1\n')

    def assert_inputs_pinned(self):
        for name, data in observe.snapshot().items():
            self.assertEqual(observe.sha(data), observe.PINS[name], name)
        self.assertEqual(observe.sha(observe.CLANG.read_bytes()), observe.PINS['clang'])

    def test_receipt_flag_mutation_rejected_by_pin(self):
        changed = copy.copy(self.snap)
        changed['receipt'] = changed['receipt'].replace(b'-ffreestanding', b'-fhosted', 1)
        self.assertNotEqual(changed['receipt'], self.snap['receipt'])
        pins = dict(observe.PINS)
        pins['receipt'] = observe.sha(changed['receipt'])  # Trust only this injected snapshot in this test.
        original_pins = dict(observe.PINS)
        with mock.patch.object(observe, 'PINS', pins), mock.patch.object(observe.subprocess, 'run') as run:
            result = observe.observe(changed)
        self.assertEqual(observe.PINS, original_pins)
        self.assertEqual(result['status'], 'stopped')
        self.assertEqual(result['error'], 'receipt flags mismatch: c')
        run.assert_not_called()

    def test_hosted_macro_stops_before_sample(self):
        for ending in (b'\n', b''):
            with self.subTest(ending=ending):
                response = SimpleNamespace(returncode=0, stdout=b'#define OTHER 2\n#define __STDC_HOSTED__ 1' + ending, stderr=b'')
                with mock.patch.object(observe.subprocess, 'run', return_value=response) as run:
                    result = observe.observe(self.snap)
                self.assertEqual(result['status'], 'stopped')
                self.assertEqual(result['error'], 'c hosted branch not disabled')
                self.assertEqual(result['modes']['c']['observed']['__STDC_HOSTED__'], '1')
                self.assertNotIn('sample_command', result['modes']['c'])
                self.assertEqual(run.call_count, 1)
                self.assertIn('-dM', run.call_args.args[0])

    def test_wrong_single_dependency_or_include_stops(self):
        for wrong in ('dependency', 'include'):
            with self.subTest(wrong=wrong):
                def compiler(argv, **kwargs):
                    cwd = Path(kwargs['cwd'])
                    expected = (cwd / 'include' / 'stdint.h').as_posix()
                    other = (cwd / 'wrong' / 'stdint.h').as_posix()
                    if '-dM' in argv:
                        return SimpleNamespace(returncode=0, stdout=b'#define __STDC_HOSTED__ 0\n', stderr=b'')
                    dep = Path(argv[argv.index('-MF') + 1])
                    dep.write_text('sample: ' + (other if wrong == 'dependency' else expected), encoding='utf-8')
                    trace = other if wrong == 'include' else expected
                    return SimpleNamespace(returncode=0, stdout=b'', stderr=('. ' + trace + '\n').encode())

                with mock.patch.object(observe.subprocess, 'run', side_effect=compiler) as run:
                    result = observe.observe(self.snap)
                self.assertEqual(result['status'], 'stopped')
                self.assertEqual(result['error'], 'c unexpected dependencies' if wrong == 'dependency' else 'c unexpected include trace')
                self.assertEqual(run.call_count, 2)
                entry = result['modes']['c']
                self.assertEqual(len(entry['dependency_list']), 1)
                if wrong == 'include':
                    self.assertEqual(len(entry['include_trace']), 1)

    def test_actual_observation_both_modes(self):
        self.assert_inputs_pinned()
        self.addCleanup(self.assert_inputs_pinned)
        real_run = observe.subprocess.run
        calls = []
        def compiler(argv, **kwargs):
            calls.append((argv, kwargs))
            return real_run(argv, **kwargs)
        systemroot = os.environ['SystemRoot']  # Explicitly trusted host setting, not authenticated.
        self.assertTrue(Path(systemroot).is_absolute())
        with mock.patch.dict(os.environ, {'CPATH': 'poison-cpath', 'CL': 'poison-cl', 'CCC_OVERRIDE_OPTIONS': 'poison-ccc'}), mock.patch.object(observe.subprocess, 'run', side_effect=compiler):
            result = observe.observe(self.snap)
        self.assertEqual(len(calls), 4)
        for argv, kwargs in calls:
            cwd = Path(kwargs['cwd'])
            self.assertEqual(kwargs['env'], {'SystemRoot': systemroot, 'PATH': str(cwd), 'TEMP': str(cwd), 'TMP': str(cwd)})
        self.assertFalse(result['passed'])
        self.assertEqual(result['status'], 'observed', result.get('error'))
        for mode, version in [('c', '201112L'), ('cpp', None)]:
            entry = result['modes'][mode]
            self.assertEqual(entry['observed']['__STDC_HOSTED__'], '0')
            self.assertEqual(entry['observed']['__STDC_VERSION__'], version)
            self.assertEqual(entry['observed']['__cplusplus'], '201703L' if mode == 'cpp' else None)
            sample = entry['sample_command']
            cwd = Path(next(kwargs['cwd'] for argv, kwargs in calls if argv == sample['argv']))
            expected = cwd / 'include' / 'stdint.h'
            self.assertEqual(entry['dependency_list'], [expected.as_posix()])
            self.assertEqual(len(entry['include_trace']), 1)
            self.assertTrue(entry['include_trace'][0].startswith('. '))
            self.assertEqual(Path(entry['include_trace'][0][2:]).resolve(), expected.resolve())
            self.assertEqual(sample['exit'], 0)
        self.assertEqual(result['clang']['pre_sha256'], result['clang']['post_sha256'])

    def test_actual_synthetic_flags_and_missing_header(self):
        self.assert_inputs_pinned()
        self.addCleanup(self.assert_inputs_pinned)
        with tempfile.TemporaryDirectory(prefix='freestanding-test-') as tmp:
            cwd = Path(tmp).resolve()
            (cwd / 'include').mkdir()
            env = {'SystemRoot': os.environ['SystemRoot'], 'PATH': str(cwd), 'TEMP': str(cwd), 'TMP': str(cwd)}
            for mode in ('c', 'cpp'):
                with self.subTest(mode=mode):
                    hosted = observe.run_one(self.flags[mode] + ['-fhosted'], cwd, env, b'', ['-E', '-dM'])
                    self.assertEqual(hosted['exit'], 0)
                    self.assertEqual(observe.macros(hosted['stdout']).get('__STDC_HOSTED__'), '1')
                    missing = observe.run_one(self.flags[mode], cwd, env, b'#include <unexpected.h>\n', ['-E', '-H'])
                    self.assertNotEqual(missing['exit'], 0)
                    self.assertIn('unexpected.h', missing['stderr'])


if __name__ == '__main__':
    unittest.main()
