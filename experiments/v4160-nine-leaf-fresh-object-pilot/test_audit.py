from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('pilot', Path(__file__).with_name('audit.py'))
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class InvestigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = pilot.PROOF.read_bytes()
        if pilot.sha(raw) != pilot.PROOF_PIN:
            raise ValueError('proof pin mismatch')
        ns = {'__name__': '_test_proof_', '__file__': str(pilot.PROOF)}
        exec(compile(raw, str(pilot.PROOF), 'exec'), ns)
        tree, _, prep = ns['load']()
        cls.tree = ns['model'](tree, prep)

    def checked_report(self, *args):
        # Patch both convenience APIs and lower-level platform-specific launchers.
        with ExitStack() as stack:
            launches = []
            for module, names in ((subprocess, ('run', 'Popen')),
                                  (os, ('system',) + tuple(n for n in dir(os) if n.startswith('spawn')))):
                for name in names:
                    launches.append(stack.enter_context(mock.patch.object(
                        module, name, side_effect=AssertionError('process launch: ' + name))))
            result = pilot.report(*args)
            for launch in launches:
                launch.assert_not_called()
        self.assertIs(result['compiler_invoked'], False)
        return result

    def test_closed_never_claimed(self):
        report = self.checked_report()
        self.assertEqual(report, self.checked_report(self.tree))
        self.assertFalse(report['passed'])
        self.assertFalse(report['dependency_closure'])
        self.assertFalse(report['compiler_invoked'])
        self.assertEqual(len(report['include_edges']), 4)

    def test_source_and_header_mutation_rejected(self):
        for path in (pilot.SOURCE, pilot.HEADER):
            changed = dict(self.tree)
            changed[path] += b'\n/* mutation */\n'
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'tree bytes changed'):
                pilot.inspect(changed)

    def test_macro_options_order_and_forms(self):
        m = pilot.MACRO
        for flags, expected in [([], 'unspecified'), (['-D' + m + '=0'], 'defined'),
                                (['-D', m, '-U' + m], 'undefined'),
                                (['-U', m, '-D', m + '=1'], 'defined'),
                                (['-D' + m + '_OTHER'], 'unspecified'),
                                (['-D' + m + '(x)=x'], 'defined'),
                                (['-D', m + '(x)=x', '-U' + m], 'undefined'),
                                (['-U', m, '-D', m + '(x)=x'], 'defined')]:
            with self.subTest(flags=flags):
                self.assertEqual(pilot.macro_option_state(flags), expected)
        with self.assertRaisesRegex(ValueError, 'missing argument'):
            pilot.macro_option_state(['-D'])
        for flags in (['-DHELPER(x)=x'], ['-D', 'HELPER(x)=x']):
            with self.subTest(flags=flags), self.assertRaisesRegex(ValueError, 'unsupported by audit policy'):
                pilot.macro_option_state(flags)

    def test_function_define_then_undefine_report(self):
        for flags in (['-D' + pilot.MACRO + '(x)=x', '-U' + pilot.MACRO],
                      ['-D', pilot.MACRO + '(x)=x', '-U', pilot.MACRO]):
            changed = dict(self.tree)
            manifest = json.loads(changed['src/source-build-manifest.json'])
            manifest['code_profiles']['irq-bank']['c'].extend(flags)
            changed['src/source-build-manifest.json'] = json.dumps(manifest).encode()
            with self.subTest(flags=flags):
                result = self.checked_report(changed)
                self.assertEqual(result['host_test_macro_direct_options']['c'], 'undefined')

    def test_mutations_fail_closed_with_specific_errors(self):
        cases = []
        for lang, flags in [('c', ['-D', pilot.MACRO + '=0']),
                            ('cpp', ['-U' + pilot.MACRO, '-D' + pilot.MACRO]),
                            ('c', ['-D' + pilot.MACRO + '(x)=x']),
                            ('cpp', ['-U', pilot.MACRO, '-D', pilot.MACRO + '(x)=x'])]:
            changed = dict(self.tree)
            manifest = json.loads(changed['src/source-build-manifest.json'])
            manifest['code_profiles']['irq-bank'][lang].extend(flags)
            changed['src/source-build-manifest.json'] = json.dumps(manifest).encode()
            cases.append((changed, 'profile ' + lang + ' defines ' + pilot.MACRO))
        for flags in (['-DHELPER(x)=x'], ['-D', 'HELPER(x)=x']):
            changed = dict(self.tree)
            manifest = json.loads(changed['src/source-build-manifest.json'])
            manifest['code_profiles']['irq-bank']['c'].extend(flags)
            changed['src/source-build-manifest.json'] = json.dumps(manifest).encode()
            cases.append((changed, 'function-like -D unsupported by audit policy: HELPER(x)=x'))
        changed = dict(self.tree)
        changed[pilot.SOURCE] += b'\n#include "unexpected.h"\n'
        cases.append((changed, 'source includes changed'))
        for path in (pilot.SOURCE, pilot.HEADER):
            changed = dict(self.tree)
            changed[path] += b'\n/* mutation */\n'
            cases.append((changed, 'tree bytes changed: ' + path))
        for snapshot, error in cases:
            with self.subTest(error=error):
                report = self.checked_report(snapshot)
                for key in ('passed', 'dependency_closure', 'compiler_invoked'):
                    self.assertIs(report[key], False)
                self.assertEqual(report['error'], error)

    def test_unit_mapping_mutation_rejected(self):
        changed = dict(self.tree)
        manifest = json.loads(changed['src/source-build-manifest.json'])
        next(u for u in manifest['native_units'] if u['name'] == 'init-mask')['profile'] = 'standard'
        changed['src/source-build-manifest.json'] = json.dumps(manifest).encode()
        self.assertEqual(self.checked_report(changed)['error'], 'unit identity changed')


if __name__ == '__main__':
    unittest.main()
