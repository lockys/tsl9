import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name('check.py')
spec = importlib.util.spec_from_file_location('turn48', SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class Tests(unittest.TestCase):
    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['--unknown'], ['--force-false']):
                with self.subTest(opt=opt, args=args):
                    p = subprocess.run([sys.executable, '-B', *opt, str(SCRIPT), *args], capture_output=True, text=True)
                    self.assertEqual(p.returncode, 1, p.stderr)
                    r = json.loads(p.stdout)
                    self.assertFalse(r['passed'])
                    self.assertEqual(r['bounded_passed'], not args, r)
                    self.assertEqual(set(r['pre']), {'bin', 'source_context', 'candidate'})
                    self.assertEqual(r['pre'], r['post'])
                    self.assertEqual(r['source_correspondence'], 'unknown')

    def test_independent_fields_and_mutations(self):
        self.assertEqual(check.decode_half(0x67c1), ('lui', 15, 16))
        self.assertEqual(check.decode_half(0x17f9), ('addi', 15, -2))
        self.assertEqual(check.decode_half(0x67c1 ^ (1 << 7)), ('lui', 14, 16))
        self.assertEqual(check.decode_half(0x17f9 ^ (1 << 2)), ('addi', 15, -1))
        window = bytes.fromhex('c167 f917 630cf700')
        check.check_window(window)
        for i in range(64):
            changed = bytearray(window)
            changed[i // 8] ^= 1 << (i % 8)
            with self.subTest(bit=i), self.assertRaises(ValueError):
                check.check_window(changed)

    def test_candidate_grammar_and_semantics(self):
        candidate = check.CANDIDATE.read_bytes()
        check.check_candidate(candidate)
        # Whitespace is not identity: the grammar check is independent of the pin.
        check.check_candidate(candidate.replace(b'return out;', b'return\n out ;'))
        for old, new, message in (
            (b'x15;', b'x14;', 'candidate output register'),
            (b'out.x15', b'out.x14', 'candidate output register'),
            (b'(uintmax_t)2', b'(uintmax_t)1', 'candidate constant'),
            (b'(uintmax_t)16', b'(uintmax_t)17', 'candidate constant'),
            (b'<< 12', b'<< 11', 'candidate constant'),
            (b'return out;', b'return out; out.x15 = 0;', 'candidate grammar'),
            (b'return out;', b'/* comment */ return out;', 'candidate lexical error'),
            (b'return out;', b'#define out other\nreturn out;', 'candidate lexical error'),
            (b'prefix_8a7a(void)', b'prefix_8a7a()', 'candidate grammar'),
        ):
            with self.subTest(new=new):
                self.assertEqual(candidate.count(old), 1)
                with self.assertRaises(ValueError) as error:
                    check.check_candidate(candidate.replace(old, new))
                self.assertEqual(str(error.exception), message)

    def test_failure_snapshots_and_drift(self):
        pins = dict(check.PINS)
        path, _ = pins['source_context']
        pins['source_context'] = (path, 'bad')
        with patch.object(check, 'PINS', pins):
            r = check.run()
        self.assertFalse(r['bounded_passed'])
        self.assertIn('pre pin source_context', ' '.join(r['errors']))
        self.assertIn('post pin source_context', ' '.join(r['errors']))
        self.assertEqual(set(r['pre']), set(r['post']))
        original = check.snapshot
        calls = []
        def drift():
            data, details = original()
            calls.append(1)
            if len(calls) == 2:
                data['candidate'] += b'changed'
            return data, details
        with patch.object(check, 'snapshot', side_effect=drift):
            r = check.run()
        self.assertFalse(r['bounded_passed'])
        self.assertIn('post pin candidate', r['errors'])
        self.assertIn('pre/post drift or missing candidate', r['errors'])


if __name__ == '__main__':
    unittest.main()
