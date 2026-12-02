import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE / 'probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

class Diagnostics(unittest.TestCase):
    def test_receipt_and_mutations(self):
        receipt = json.loads((HERE / 'result-p3-receipt-normal.json').read_text())
        self.assertEqual(set(receipt['modes']), {'c', 'cpp'})
        for mode, entry in receipt['modes'].items():
            cases = entry['missing_witness_undefined']
            self.assertEqual(set(cases), set(probe.REFERENCES))
            for name, case in cases.items():
                stderr = case['stderr']
                # Extract the recorded object path, but bind it to this case's mode.
                object_path = stderr.split('>>>               ', 1)[1].split(':(', 1)[0]
                self.assertTrue(object_path.endswith('NOT-FLASHABLE-candidate-aliases-' + mode + '.o'))
                def check(text, code=1, stdout=''):
                    return probe.check_missing_diagnostic(CompletedProcess([], code, stdout, text), mode, name, object_path)
                self.assertEqual(check(stderr), case['references'])
                caller, count = probe.REFERENCES[name]
                if mode == 'cpp' and name == '__tsl9v4160_data_2000b18c':
                    caller += '(unsigned int, unsigned int, unsigned int, unsigned int)'
                note = '>>> referenced by return_leaf.c\n>>>               ' + object_path + ':(' + caller + ')\n'
                wrong = note.replace(caller, 'wrong_caller')
                badline = wrong.splitlines()[1]
                mutations = [
                    (stderr.replace(note, wrong, 1), 'missing diagnostic: wrong object note: ' + badline),
                    (stderr.replace(note, note + note, 1), 'missing diagnostic: reference count'),
                    (stderr + 'ld.lld: warning: bad\n', 'missing diagnostic: invalid suggestion' if name in probe.SUGGESTIONS else 'missing diagnostic: unexpected note: ld.lld: warning: bad'),
                ]
                if name == '__tsl9v4160_data_2000b18c':
                    other_mode = 'cpp' if mode == 'c' else 'c'
                    with self.assertRaises(ValueError) as ex:
                        probe.check_missing_diagnostic(CompletedProcess([], 1, '', stderr), other_mode, name, object_path)
                    self.assertEqual(str(ex.exception), 'missing diagnostic: wrong object note: >>>               ' + object_path + ':(' + caller + ')')
                if name in probe.SUGGESTIONS:
                    suggestion = probe.SUGGESTIONS[name]
                    self.assertEqual(check(stderr.split('>>> did you mean:', 1)[0]), count)
                    suggestion_line = '>>> did you mean: ' + suggestion
                    mutations += [
                        (stderr.replace(suggestion_line, '>>> did you mean: wrong'), 'missing diagnostic: unexpected note: >>> did you mean: wrong'),
                        (stderr + suggestion_line + '\n', 'missing diagnostic: invalid suggestion'),
                        (stderr.replace('>>> defined in: ' + object_path, '>>> defined in: wrong.o'), 'missing diagnostic: invalid suggestion'),
                    ]
                for text, reason in mutations:
                    with self.subTest(mode=mode, name=name, reason=reason):
                        with self.assertRaises(ValueError) as ex: check(text)
                        self.assertEqual(str(ex.exception), reason)
                for code, stdout, reason in [(0, '', 'missing diagnostic: exit code'), (1, 'x', 'missing diagnostic: stdout')]:
                    with self.assertRaises(ValueError) as ex: check(stderr, code, stdout)
                    self.assertEqual(str(ex.exception), reason)

    def test_success_paths_reject_warning(self):
        for label, cmd in [
            ('LLD version', ['ld.lld', '--version']),
            ('Python child fake.py', [sys.executable, '-c', 'wrapper']),
            ('c link baseline', ['ld.lld', '-o', 'baseline.elf']),
            ('cpp link final', ['ld.lld', '-o', 'final.elf']),
            ('c link wrongstate_byte', ['ld.lld', '-o', 'wrong.elf']),
            ('c link wronggp', ['ld.lld', '-o', 'wronggp.elf']),
            ('c TX clang', ['clang', '-c', 'tx.c']),
            ('c TX llvm-readelf', ['llvm-readelf', '-r', 'tx.o']),
            ('c TX ld.lld', ['ld.lld', '-o', 'tx.elf']),
            ('c TX llvm-objcopy', ['llvm-objcopy', 'tx.elf', 'tx.bin']),
        ]:
            with self.subTest(label=label):
                checks = []
                expected = probe.NO_ENTRY_WARNING if ' link ' in label or label.endswith('TX ld.lld') else ''
                warning = expected + 'fake warning\n'
                with patch.object(probe.subprocess, 'run', return_value=CompletedProcess(cmd, 0, '', warning)) as fake:
                    with self.assertRaises(ValueError) as ex:
                        probe.run_success(cmd, checks, label, expected)
                self.assertEqual(str(ex.exception), label + ': unexpected stderr: ' + warning)
                fake.assert_called_once_with(cmd, capture_output=True, text=True)
                self.assertEqual(checks, [{'label': label, 'command': cmd, 'returncode': 0, 'stderr': warning, 'expected_stderr': expected}])
                with patch.object(probe.subprocess, 'run', return_value=CompletedProcess(cmd, 0, 'ok', expected)):
                    self.assertEqual(probe.run_success(cmd, [], label, expected).stdout, 'ok')

if __name__ == '__main__':
    unittest.main()
