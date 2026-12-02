import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import check


class Tests(unittest.TestCase):
    def setUp(self):
        self.paths = {'proposal.patch': check.PATCH, 'control.patch': check.CONTROL,
                      **{n: check.ROOT / n for n in check.NAMES}}
        self.data = {k: check.read(v) for k, v in self.paths.items()}

    def test_derivation_and_projection(self):
        control, candidate = self.data['control.patch'], self.data['proposal.patch']
        self.assertEqual(check.sha(control), check.CONTROL_SHA256)
        self.assertEqual(check.sha(candidate), check.PATCH_SHA256)
        self.assertEqual(control.count(check.OLD), 1)
        self.assertEqual(candidate, control.replace(check.OLD, check.NEW))
        originals = {n: self.data[n] for n in check.NAMES}
        a, b = check.apply(control, originals), check.apply(candidate, originals)
        self.assertEqual(a[check.NAMES[0]], b[check.NAMES[0]])
        old, new = check.OLD[1:], check.NEW[1:]
        self.assertEqual(a[check.NAMES[1]].count(old), 1)
        self.assertEqual(a[check.NAMES[1]].replace(old, new), b[check.NAMES[1]])
        report = check.check(self.paths)
        self.assertTrue(report['local_apply'], report)
        self.assertFalse(report['global_passed'])
        self.assertEqual(report['before'], report['after'])

    def test_mutants_missing_each_switch(self):
        for replacement in (check.OLD, b'+if ($NoCapabilityProbes) {\r\n'):
            mutant = self.data['proposal.patch'].replace(check.NEW, replacement)
            data = dict(self.data, **{'proposal.patch': mutant})
            by_path = {str(self.paths[k]): v for k, v in data.items()}
            with self.subTest(replacement=replacement), \
                 patch.object(check, 'read', side_effect=lambda p: by_path[str(p)]), \
                 patch.object(check, 'PATCH_SHA256', check.sha(mutant)):
                report = check.check(self.paths)
                self.assertFalse(report['local_apply'])
                self.assertTrue(report['errors'])

    def test_exact_context_and_counts(self):
        originals = {n: self.data[n] for n in check.NAMES}
        p = self.data['proposal.patch']
        for mutant in (p.replace(b'@@ -200,6 +200,24 @@', b'@@ -201,6 +200,24 @@', 1),
                       p.replace(b'             Name =', b'             name =', 1),
                       p + p):
            with self.subTest(mutant=mutant[:100]), self.assertRaises(ValueError):
                check.apply(mutant, originals)

    def test_failure_reports_each_input_hash_independently(self):
        for scenario in ('unknown args', 'malformed patch', 'missing file', 'drift'):
            with self.subTest(scenario=scenario):
                calls = []
                names_by_path = {v: k for k, v in self.paths.items()}
                initial = dict(self.data)
                if scenario == 'malformed patch':
                    initial['proposal.patch'] = b'malformed\n'
                def read(path):
                    calls.append(path)
                    name = names_by_path[path]
                    if scenario == 'missing file' and name == check.NAMES[0]:
                        raise OSError('unreadable')
                    value = initial[name]
                    if scenario == 'drift' and name == check.NAMES[1] and len(calls) > len(self.paths):
                        value += b'x'
                    return value
                args = ['unexpected'] if scenario == 'unknown args' else []
                with patch.object(check, 'read', side_effect=read):
                    report = check.check(self.paths, args)
                self.assertEqual(calls, list(self.paths.values()) * 2)
                self.assertFalse(report['passed'])
                self.assertFalse(report['global_passed'])
                self.assertFalse(report['local_apply'])
                self.assertTrue(report['errors'])
                self.assertNotIn('projected_sha256', report)
                expected_before = {k: check.sha(v) for k, v in initial.items()}
                expected_after = dict(expected_before)
                if scenario == 'missing file':
                    expected_before[check.NAMES[0]] = expected_after[check.NAMES[0]] = None
                if scenario == 'drift':
                    expected_after[check.NAMES[1]] = check.sha(initial[check.NAMES[1]] + b'x')
                self.assertEqual(report['before'], expected_before)
                self.assertEqual(report['after'], expected_after)

    def test_cli_both_modes(self):
        for flag in ('-B', '-OB'):
            for args in ([], ['unexpected']):
                result = subprocess.run([sys.executable, flag, str(check.HERE / 'check.py'), *args],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, '')
                report = json.loads(result.stdout)
                self.assertFalse(report['passed'])
                self.assertFalse(report['global_passed'])
                self.assertEqual(report['local_apply'], not args)


if __name__ == '__main__':
    unittest.main()
