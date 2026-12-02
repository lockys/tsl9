import importlib.util
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('closure', HERE / 'audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        proof = audit.load_proof()
        raw = proof['PILOT'].read_bytes()
        if proof['digest'](raw) != proof['PIN']:
            raise ValueError('pilot pin mismatch')
        pilot = {'__name__': '_test_pilot_', '__file__': str(proof['PILOT'])}
        exec(compile(raw, str(proof['PILOT']), 'exec'), pilot)
        raw = pilot['PROOF'].read_bytes()
        if pilot['sha'](raw) != pilot['PROOF_PIN']:
            raise ValueError('tree proof pin mismatch')
        ns = {'__name__': '_test_tree_', '__file__': str(pilot['PROOF'])}
        exec(compile(raw, str(pilot['PROOF']), 'exec'), ns)
        tree, _, prep = ns['load']()
        cls.tree = ns['model'](tree, prep)
        cls.pilot = pilot

    def test_real_and_mutations(self):
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('launch')):
            result = audit.report()
            self.assertNotIn('error', result)
            self.assertFalse(result['dependency_closure'])
            self.assertFalse(result['compiler_invoked'])
            for lang in ('c', 'cpp'):
                self.assertIsNone(result['languages'][lang]['stdint_chain'])
            for path in (self.pilot['SOURCE'], self.pilot['HEADER']):
                changed = dict(self.tree)
                changed[path] += b'\n/* mutation */\n'
                self.assertIn('tree bytes changed', audit.report(changed)['error'])
            changed = dict(self.tree)
            changed[self.pilot['SOURCE']] += b'\n#include <extra.h>\n'
            self.assertEqual(audit.report(changed)['error'], 'source includes changed')
            for lang in ('c', 'cpp'):
                changed = dict(self.tree)
                manifest = json.loads(changed['src/source-build-manifest.json'])
                manifest['code_profiles']['irq-bank'][lang].append('-DTSL9_IRQ_REGISTERS_HOST_TEST=0')
                changed['src/source-build-manifest.json'] = json.dumps(manifest).encode()
                self.assertIn('defines TSL9_IRQ_REGISTERS_HOST_TEST', audit.report(changed)['error'])

    def test_header_include_mutation(self):
        # Inject the real model snapshot so outer inventory checks do not mask
        # the include guards. Verify the preceding source guard explicitly.
        source = self.tree[self.pilot['SOURCE']]
        self.assertEqual(re.findall(rb'^\s*#\s*include\s*([^\r\n]+)', source, re.M),
                         [b'<stdint.h>', b'"../irq/native_io.h"'])
        self.pilot['inspect'](self.tree)
        changed = dict(self.tree)
        changed[self.pilot['HEADER']] += b'\n#include <extra.h>\n'
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('launch')):
            self.assertEqual(audit.report(changed)['error'], 'header includes changed')

    def test_pin(self):
        with mock.patch.object(audit, 'PIN', '0' * 64):
            self.assertEqual(audit.report()['error'], 'preprocess proof pin mismatch')

    def test_cli(self):
        for flags in ([], ['-O']):
            for args in ([], ['@evil.rsp'], ['--target=other']):
                p = subprocess.run([sys.executable, *flags, '-B', str(HERE / 'audit.py'), *args],
                                   capture_output=True, text=True, timeout=120)
                self.assertEqual(p.returncode, 1, p.stderr)
                result = json.loads(p.stdout)
                self.assertFalse(result['passed'])
                self.assertFalse(result['compiler_invoked'])
                if args:
                    self.assertEqual(result['error'], 'no arguments accepted')


if __name__ == '__main__':
    unittest.main()
