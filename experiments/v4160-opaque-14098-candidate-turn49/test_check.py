import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name('check.py')
spec = importlib.util.spec_from_file_location('check14098', SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class StaticTests(unittest.TestCase):
    def test_decoding_and_mutations(self):
        self.assertEqual(check.decode(check.RAW), ([(1, 188), (8, 184), (9, 180), (18, 176), (19, 172)], 192))
        changed = bytearray(check.RAW)
        changed[0] ^= 4
        self.assertNotEqual(check.decode(changed)[0][0], (1, 188))
        for bit in range(112):
            changed = bytearray(check.RAW)
            changed[bit // 8] ^= 1 << (bit % 8)
            with self.subTest(bit=bit), self.assertRaises(ValueError):
                check.check_window(changed)

    def test_incoming_mutations(self):
        raw = bytes.fromhex('ef40efb1b1ba')
        check.check_incoming(raw)
        for bit in range(48):
            changed = bytearray(raw)
            changed[bit // 8] ^= 1 << (bit % 8)
            with self.subTest(bit=bit), self.assertRaises(ValueError):
                check.check_incoming(changed)

    def test_candidate_structural_semantics(self):
        raw = check.PINS['candidate'][0].read_bytes()
        check.check_candidate(raw)
        check.check_candidate(raw.replace(b'return r;', b'return\n r ;'))
        for old, new in [(b'frame + 188', b'frame + 184'),
                         (b'r.s0 =', b'r.s1 ='),
                         (b'<< 24', b'<< 16'),
                         (b'sp + 192', b'sp + 191'),
                         (b'return r;', b'return r; r.sp = 0;'),
                         (b'const unsigned char frame', b'volatile unsigned char frame')]:
            self.assertEqual(raw.count(old), 1)
            with self.subTest(old=old), self.assertRaises(ValueError):
                check.check_candidate(raw.replace(old, new))

    def test_source_mutations(self):
        raw = check.PINS['source'][0].read_bytes()
        check.check_source(raw)
        for old, new in [(b'lw ra, 188(sp)', b'lw ra, 184(sp)'),
                         (b'addi sp, sp, 192', b'addi sp, sp, 191'),
                         (b'"ret\\n"', b'"nop\\n"')]:
            self.assertEqual(raw.count(old), 1)
            with self.assertRaises(ValueError):
                check.check_source(raw.replace(old, new))

    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['--unknown'], ['--help']):
                p = subprocess.run([sys.executable, '-B', *opt, str(SCRIPT), *args], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1, p.stderr)
                result = json.loads(p.stdout)
                self.assertFalse(result['passed'])
                self.assertEqual(result['bounded_passed'], not args, result)
                self.assertEqual(result['pre'], result['post'])
                self.assertEqual(set(result['pre']), set(check.PINS))

    def test_error_and_post_drift(self):
        pins = dict(check.PINS)
        path, _ = pins['source']
        pins['source'] = (path, 'bad')
        with patch.object(check, 'PINS', pins):
            result = check.run()
        self.assertFalse(result['bounded_passed'])
        self.assertIn('post pin source', result['errors'])
        self.assertEqual(set(result['pre']), set(result['post']))
        original = check.snapshot
        count = []
        def drift():
            data, details = original()
            count.append(1)
            if len(count) == 2:
                data['candidate'] += b'x'
            return data, details
        with patch.object(check, 'snapshot', side_effect=drift):
            result = check.run()
        self.assertIn('pre/post drift or missing candidate', result['errors'])


if __name__ == '__main__':
    unittest.main()
