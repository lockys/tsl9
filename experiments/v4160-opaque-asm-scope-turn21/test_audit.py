import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('audit', HERE / 'audit.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.target = a.read_pinned('target')
        cls.adjacent = a.read_pinned('adjacent')

    def fail_exact(self, msg, fn):
        with self.assertRaises(ValueError) as e: fn()
        self.assertEqual(str(e.exception), msg)

    def test_original(self):
        self.assertEqual(a.audit()['target']['asm_statements'], [{'line': 8, 'end_line': 38}])

    def test_true_source_mutations(self):
        raw = self.target
        # All edits operate on the actual pinned source bytes, not toy fixtures.
        cases = [
            (raw.replace(b'__asm__ volatile', b'__as\\\nm__ volatile'), None, 8),
            (raw.replace(b'__asm__ volatile', b'__as\\\r\nm__ volatile'), None, 8),
            (raw.replace(b'__asm__ volatile', b'/* asm */ __asm__ volatile'), None, 8),
            (raw.replace(b'__asm__ volatile', b'// __asm__ volatile'), 'target asm inventory', None),
            (raw.replace(b'__asm__ volatile(', b'"__asm__ volatile(";'), 'target asm inventory', None),
            (raw.replace(b'__asm__ volatile', b'__asm__ volatile /*'), 'unterminated comment', None),
            (raw.replace(b'__asm__ volatile', b'__asm__ volatile "'), 'unterminated literal', None),
            (raw + b'\xff', 'invalid UTF-8', None),
            (raw[:raw.index(b'".option pop')], 'unterminated asm', None),
            (raw.replace(b'"jal ra, tsl9_dispatch17_feature_82a8\\n"', b'"jal ra, changed\\n"'), 'target boundary listing', None),
        ]
        for mutated, error, line in cases:
            with self.subTest(error=error, line=line):
                if error: self.fail_exact(error, lambda: a.check_content('target', mutated))
                else: self.assertEqual(a.inventory(mutated)['asm_statements'][0]['line'], line)
        both = self.adjacent.replace(b'__asm__ volatile', b'asm volatile')
        self.assertEqual(a.inventory(both)['asm_statements'][0]['line'], 8)
        self.fail_exact('adjacent asm inventory', lambda: a.check_content('adjacent', self.adjacent.replace(b'__asm__', b'not_asm')))

    def test_directives_and_lexical_boundaries(self):
        raw = self.target.replace(b'#ifdef __cplusplus', b'#define X __as\\\nm__\n#ifdef __cplusplus', 1)
        result = a.inventory(raw)
        self.assertEqual(result['directive_asm_lines'], [2])
        self.assertEqual(result['asm_statements'][0]['line'], 10)
        self.fail_exact('target asm inventory', lambda: a.check_content('target', raw))
        raw = self.target.replace(b'__asm__ volatile', b'123asm; "asm"; /* asm */ __asm__ volatile')
        self.assertEqual(len(a.inventory(raw)['asm_statements']), 1)

    def test_digraph_directive_mutations(self):
        variants = [b'%:define X asm', b'  /* comment */ %: define X asm',
                    b'\t%\\\n:define X asm', b' /* comment\n */ %:define X asm',
                    b'  # /* comment */ define X asm', b' %\\\r\n:define X asm']
        for directive in variants:
            with self.subTest(directive=directive):
                raw = self.target + b'\n' + directive + b'\n'
                line = raw[:raw.rindex(b'asm')].count(b'\n') + 1
                self.assertIn(('identifier', 'asm', line, True), a.lex(raw))
                self.assertEqual(a.inventory(raw)['directive_asm_lines'], [line])
                self.fail_exact('target directive asm inventory', lambda: a.check_content('target', raw))
        for prefix in (b'%:%:', b'##', b'x %:', b'"%:"', b'/* %: */'):
            with self.subTest(prefix=prefix):
                raw = self.target + b'\n' + prefix + b' asm();\n'
                token = [t for t in a.lex(raw) if t[1] == 'asm'][-1]
                self.assertFalse(token[3])

    def test_pin_and_posthash_both_no_leak(self):
        original = Path.read_bytes
        reads = []
        def mutated(path):
            data = original(path)
            if str(path).endswith(('ota_dispatch_145a0.inc', 'ota_dispatch_145e6.inc')):
                reads.append(path.name)
                if len(reads) > 2: return data + b'SECRET_MARKER'
            return data
        with patch.object(Path, 'read_bytes', mutated):
            self.fail_exact('target posthash mismatch; adjacent posthash mismatch', a.audit)
        self.assertEqual(len(reads), 4)
        with patch.object(Path, 'read_bytes', lambda path: original(path) + b'SECRET_MARKER'):
            self.fail_exact('target posthash mismatch; adjacent posthash mismatch', a.audit)

    def test_cli_modes(self):
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, '-B', *flags, str(HERE / 'audit.py')], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(p.stderr, '')
            out = json.loads(p.stdout)
            self.assertFalse(out['passed'])
            self.assertTrue(out['local_checks_passed'])
            self.assertNotIn('SECRET_MARKER', p.stdout)


if __name__ == '__main__': unittest.main()
