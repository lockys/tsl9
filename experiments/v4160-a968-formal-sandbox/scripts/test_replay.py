import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import replay


class ReplayTests(unittest.TestCase):
    def run_mocked(self, baseline_changes=None, replay_changes=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reference = root / 'reference'
            reference.mkdir()
            receipt = root / 'receipt.json'
            receipt.write_text(json.dumps({'results': [None] * 250}), encoding='utf-8')
            baseline = {'passed': True, 'mode': 'actual-object-comparison',
                        'receipt': str(receipt), 'comparisons': 250}
            result = {'passed': True, 'mode': 'read-only-replay',
                      'comparisons': 250, 'target_execution': False}
            baseline.update(baseline_changes or {})
            result.update(replay_changes or {})

            def subprocess_run(args, **kwargs):
                if '--replay' in args:
                    return SimpleNamespace(returncode=0, stdout=json.dumps(result), stderr='')
                if '--tool-dir' in args and 'verify-curated-source.py' in str(args[2]):
                    if 'negative-tree' in str(args[2]):
                        return SimpleNamespace(returncode=1, stdout='', stderr='trace\nValueError: Source hash: src/native/receive/state_leaf_reads.c\n')
                    return SimpleNamespace(returncode=0, stdout=json.dumps(baseline), stderr='')
                return SimpleNamespace(returncode=0, stdout='', stderr='')

            def copytree(src, dst, **kwargs):
                Path(dst).mkdir(parents=True, exist_ok=True)

            with patch.object(replay, 'HERE', root), patch.object(replay, 'ROOT', root), \
                 patch.object(replay, 'REFERENCE_TREE', reference), \
                 patch.object(replay.sys, 'argv', ['replay.py', 'mock-run']), \
                 patch.object(replay.shutil, 'copytree', side_effect=copytree), \
                 patch.object(replay.shutil, 'copy2'), patch.object(replay.shutil, 'copyfile'), \
                 patch.object(replay.subprocess, 'run', side_effect=subprocess_run):
                replay.main()

    def test_valid_output(self):
        self.run_mocked()

    def test_replay_wrong_types_and_values(self):
        for change in ({'passed': 1}, {'target_execution': 0}, {'comparisons': 250.0},
                       {'comparisons': True}, {'mode': 1}, {'passed': False},
                       {'target_execution': True}, {'comparisons': 251},
                       {'mode': 'other'}, {'extra': None}):
            with self.subTest(change=change), self.assertRaisesRegex(SystemExit, '08-full-baseline-replay: invalid output'):
                self.run_mocked(replay_changes=change)

    def test_baseline_wrong_comparison_type(self):
        with self.assertRaisesRegex(SystemExit, '04-full-baseline: invalid output'):
            self.run_mocked(baseline_changes={'comparisons': 250.0})

    def test_missing_and_non_object_replay(self):
        for result in ({}, [], None):
            with self.subTest(result=result), self.assertRaises(ValueError):
                replay.validate_replay(result, 250)


class FaultInjectionTests(unittest.TestCase):
    labels = ('01-metadata', '02-derived', '03-derived-audit', '04-full-baseline',
              '05-aggregate-baseline', '06-integrated-validator-attempt',
              '07-derived-reaudit', '08-full-baseline-replay')
    hash_error = 'trace\nValueError: Source hash: src/native/receive/state_leaf_reads.c\n'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.reference = self.root / 'reference'
        self.reference.mkdir()
        source = self.root / 'src/native/receive/state_leaf_reads.c'
        source.parent.mkdir(parents=True)
        source.write_text('original', encoding='utf-8')
        (self.root / 'scripts').mkdir()
        prototype = self.root / 'experiments/v4160-a968-derived-provenance/prototype.py'
        prototype.parent.mkdir(parents=True)
        prototype.write_text('prototype', encoding='utf-8')
        self.receipt = self.root / 'baseline.json'
        self.receipt.write_text(json.dumps({'results': [None] * 250}), encoding='utf-8')
        self.calls = []
        self.inject = None
        self.patches = [patch.object(replay, 'HERE', self.root),
                        patch.object(replay, 'ROOT', self.root),
                        patch.object(replay, 'REFERENCE_TREE', self.reference),
                        patch.object(replay.sys, 'argv', ['replay.py', 'run']),
                        patch.object(replay.subprocess, 'run', side_effect=self.run_process)]
        for mock in self.patches:
            mock.start()
            self.addCleanup(mock.stop)

    def run_process(self, args, **kwargs):
        index = len(self.calls)
        self.calls.append((args, kwargs))
        if index == 1:
            derived = self.root / replay.sys.argv[1] / 'tree/experiments/v4160-a968-derived-provenance/attempt/derived/origin.c'
            derived.parent.mkdir(parents=True)
            derived.write_text('derived', encoding='utf-8')
        output = ''
        code, error = 0, ''
        if index == 3:
            output = json.dumps({'passed': True, 'mode': 'actual-object-comparison',
                                 'receipt': str(self.receipt), 'comparisons': 250})
        elif index == 5:
            code, error = 1, self.hash_error
        elif index == 7:
            output = json.dumps({'passed': True, 'mode': 'read-only-replay',
                                 'comparisons': 250, 'target_execution': False})
        result = SimpleNamespace(returncode=code, stdout=output, stderr=error)
        if self.inject:
            self.inject(index, result)
        return result

    def test_nonzero_stops_and_records_receipt(self):
        for index in (0, 1, 2, 3, 4, 6, 7):
            with self.subTest(stage=self.labels[index]):
                # Each run has a fresh output name under the temporary root.
                self.calls.clear()
                def inject(i, result):
                    if i == index:
                        result.returncode, result.stderr = 9, 'injected failure'
                self.inject = inject
                with patch.object(replay.sys, 'argv', ['replay.py', 'run-' + str(index)]):
                    with self.assertRaisesRegex(SystemExit, self.labels[index] + ': failed'):
                        replay.main()
                out = self.root / ('run-' + str(index))
                record = json.loads((out / (self.labels[index] + '.json')).read_text(encoding='utf-8'))
                self.assertEqual((record['returncode'], record['stderr']), (9, 'injected failure'))
                self.assertEqual(len(self.calls), index + 1)
                self.assertFalse((out / (self.labels[index + 1] + '.json')).exists() if index < 7 else False)

    def test_negative_requires_exact_hash_failure(self):
        for code, error in ((0, self.hash_error), (1, 'ValueError: Source hash: src/native/receive/state_leaf_reads.c'),
                            (1, self.hash_error + 'extra\n'), (1, 'trace\nValueError: another error\n')):
            with self.subTest(code=code, error=error):
                name = 'negative-' + str(len(list(self.root.glob('negative-*'))))
                self.calls.clear()
                def inject(i, result):
                    if i == 5:
                        result.returncode, result.stderr = code, error
                self.inject = inject
                with patch.object(replay.sys, 'argv', ['replay.py', name]):
                    with self.assertRaisesRegex(SystemExit, '06-integrated-validator-attempt: expected'):
                        replay.main()
                record = json.loads((self.root / name / (self.labels[5] + '.json')).read_text(encoding='utf-8'))
                self.assertEqual((record['returncode'], record['stderr']), (code, error))
                self.assertEqual(len(self.calls), 6)

    def test_baseline_missing_or_invalid_receipt_stops_before_replay(self):
        for kind in ('missing', 'non-json', 'wrong-results'):
            with self.subTest(kind=kind):
                self.calls.clear()
                def inject(i, result):
                    if i == 3:
                        if kind == 'missing':
                            self.receipt.unlink()
                        elif kind == 'non-json':
                            self.receipt.write_text('not json', encoding='utf-8')
                        else:
                            self.receipt.write_text(json.dumps({'results': []}), encoding='utf-8')
                self.inject = inject
                with patch.object(replay.sys, 'argv', ['replay.py', 'baseline-' + kind]):
                    with self.assertRaisesRegex(SystemExit, '04-full-baseline: invalid output or receipt'):
                        replay.main()
                self.assertEqual(len(self.calls), 4)
                self.assertTrue((self.root / ('baseline-' + kind) / (self.labels[3] + '.json')).is_file())
                self.receipt.write_text(json.dumps({'results': [None] * 250}), encoding='utf-8')

    def test_replay_bad_or_missing_receipt_and_output(self):
        for kind in ('missing receipt', 'replay failure', 'non-json', 'wrong output'):
            with self.subTest(kind=kind):
                self.calls.clear()
                def inject(i, result):
                    if i == 7:
                        if kind == 'missing receipt':
                            self.receipt.unlink()
                            result.returncode, result.stderr = 1, 'missing receipt'
                        elif kind == 'replay failure':
                            result.returncode, result.stderr = 1, 'bad receipt'
                        elif kind == 'non-json':
                            result.stdout = 'not json'
                        else:
                            result.stdout = json.dumps({'passed': False})
                self.inject = inject
                name = 'replay-' + kind.replace(' ', '-')
                with patch.object(replay.sys, 'argv', ['replay.py', name]):
                    with self.assertRaisesRegex(SystemExit, '08-full-baseline-replay:'):
                        replay.main()
                self.assertEqual(len(self.calls), 8)
                self.assertTrue((self.root / name / (self.labels[7] + '.json')).is_file())
                self.receipt.write_text(json.dumps({'results': [None] * 250}), encoding='utf-8')

    def test_existing_directory_is_untouched(self):
        out = self.root / 'run'
        out.mkdir()
        marker = out / 'marker'
        marker.write_text('keep', encoding='utf-8')
        with self.assertRaises(FileExistsError):
            replay.main()
        self.assertEqual(marker.read_text(encoding='utf-8'), 'keep')
        self.assertEqual(list(out.iterdir()), [marker])
        self.assertEqual(self.calls, [])

    def test_independent_negative_tree_and_audit_replay_calls(self):
        replay.main()
        out = self.root / 'run'
        rel = 'src/native/receive/state_leaf_reads.c'
        self.assertEqual((self.root / rel).read_text(encoding='utf-8'), 'original')
        self.assertEqual((out / 'tree' / rel).read_text(encoding='utf-8'), 'original')
        self.assertEqual((out / 'negative-tree' / rel).read_text(encoding='utf-8'), 'derived')
        self.assertEqual(len(self.calls), 8)
        for index in (2, 6):
            args, kwargs = self.calls[index]
            self.assertEqual(args[3:], ['--audit', 'attempt'])
            self.assertTrue(args[2].endswith('prototype.py'))
            self.assertEqual(kwargs['cwd'], out / 'tree')
        args, kwargs = self.calls[7]
        self.assertEqual(args[3:], ['--replay', str(self.receipt)])
        self.assertTrue(args[2].endswith('verify-curated-source.py'))
        self.assertEqual(kwargs['cwd'], out / 'tree')
        self.assertEqual(self.calls[5][1]['cwd'], out / 'negative-tree')


if __name__ == '__main__':
    unittest.main()
