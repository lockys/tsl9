import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('proof', HERE / 'proof.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class ProofTests(unittest.TestCase):
    def test_braces_in_asm_comments_and_literals(self):
        s = 'REGION void ' + p.NAME + '(void) { PORT("} { \\\" }"); /* } */ if (1) { x(); } // }\n } trailing'
        a, b = p.span(s, p.NAME)
        self.assertEqual(s[a:b], s[:s.index(' trailing')])

    def test_mutated_target_and_unexpected_name(self):
        s = p.snapshots()['source'].decode()
        a, b = p.span(s, p.NAME)
        mutated = s[:a] + s[a:b].replace('REGS;', 'REGS; /* x */', 1) + s[b:]
        with self.assertRaisesRegex(ValueError, '^target changed$'): p.transform(mutated, s)
        with self.assertRaisesRegex(ValueError, '^alias or unexpected name use$'): p.transform(s + '\n' + p.NAME, s)

    def test_real_source_directives_and_spliced_comments(self):
        s = p.snapshots()['source'].decode()
        a, b = p.span(s, p.NAME)
        opening = s.index('{', a, b) + 1
        directive = s[:opening] + '\n#define TRAP }\n' + s[opening:]
        with self.assertRaisesRegex(ValueError, '^directive in function$'):
            p.transform(directive, s)
        continued = s[:opening] + '\n// hidden \\\n }\n' + s[opening:]
        ca, cb = p.span(continued, p.NAME)
        self.assertEqual(continued[ca:cb], s[a:opening] + '\n// hidden \\\n }\n' + s[opening:b])
        with self.assertRaisesRegex(ValueError, '^target changed$'):
            p.transform(continued, s)
        outside = '#define TRAP { } }\n' + s
        oa, ob = p.span(outside, p.NAME)
        self.assertEqual(outside[oa:ob], s[a:b])
        with self.assertRaisesRegex(ValueError, '^surrounding changed$'):
            p.transform(outside, s)
        conditional = s[:a] + '#if X\n' + s[a:b] + '\n#endif\n' + s[b:]
        with self.assertRaisesRegex(ValueError, '^ambiguous directive boundary$'):
            p.transform(conditional, s)

    def test_fail_closed_both_modes(self):
        for flags in ([], ['-O']):
            result = subprocess.run([sys.executable, '-B', *flags, str(HERE / 'proof.py')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads(result.stdout)
            self.assertFalse(report['passed'])
            self.assertTrue(report['transformation_checks_passed'], report)
            self.assertEqual(len(report['negative_guards']), 5)

if __name__ == '__main__': unittest.main()
