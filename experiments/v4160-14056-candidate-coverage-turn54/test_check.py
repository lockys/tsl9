import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import check


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = check.BIN.read_bytes()
        cls.source = check.SRC.read_bytes()
        cls.candidate = check.CANDIDATE.read_bytes()

    def test_actual_inputs(self):
        check.verify(self.binary, self.source, self.candidate)
        self.assertEqual(check.decode(self.binary[0xc056:0xc062]), check.EXPECTED)

    def test_each_byte_and_source_structure(self):
        span = self.binary[0xc056:0xc062]
        for i in range(12):
            mutated = bytearray(span)
            mutated[i] ^= 1
            with self.subTest(byte=i):
                try:
                    result = check.decode(mutated)
                except ValueError:
                    continue
                self.assertNotEqual(result, check.EXPECTED)
        for old, new in [(b'184(sp)', b'180(sp)'), (b'addi sp, sp, -192', b'addi sp, sp, -191')]:
            self.assertIn(old, self.source)
            with self.assertRaises(ValueError):
                check.source_structure(self.source.replace(old, new, 1))
        b = bytearray(self.binary); b[0xc056] ^= 1
        with self.assertRaisesRegex(ValueError, 'BIN identity'):
            check.verify(bytes(b), self.source, self.candidate)
        with self.assertRaisesRegex(ValueError, 'source identity'):
            check.verify(self.binary, self.source.replace(b'184(sp)', b'180(sp)', 1), self.candidate)

    def test_candidate_mutations(self):
        pairs = [(b'frame + 184, s0', b'frame + 180, s0'),
                 (b'frame + 184, s0', b'frame + 184, s1'),
                 (b'UINTMAX_C(192)', b'UINTMAX_C(191)'),
                 (b'v >> 24', b'v >> 16'),
                 (b'put32le(frame + 188, ra);\n    put32le(frame + 172, s3);', b'put32le(frame + 172, s3);\n    put32le(frame + 188, ra);'),
                 (b'#endif\n\n/* The caller provides a 192-byte frame and disjoint output storage. */\n', b'#endif ')]
        for old, new in pairs:
            with self.subTest(old=old):
                self.assertIn(old, self.candidate)
                with self.assertRaises(ValueError):
                    check.candidate_structure(self.candidate.replace(old, new, 1))

    def test_candidate_line_splices(self):
        for newline in (b'\n', b'\r\n'):
            splice = b'\\' + newline
            # After C phase 2 the first comment ends before the extra declaration.
            mutation = b'/* *' + splice + b'/ int extra; /* */\n' + self.candidate
            cases = (mutation,
                     b'// hidden' + splice + b'int extra;\n' + self.candidate,
                     b'"inside' + splice + b'string"\n' + self.candidate,
                     b'/* "inside' + splice + b'string" */\n' + self.candidate)
            for candidate in cases:
                with self.subTest(newline=newline, candidate=candidate[:50]):
                    with self.assertRaisesRegex(ValueError, '^candidate line splice$'):
                        check.verify(self.binary, self.source, candidate)
        # A backslash followed by the letter n is not a physical line splice.
        check.verify(self.binary, self.source, b'/* "literal \\n" */\n' + self.candidate)

    def test_cli_success_and_errors(self):
        script = Path(check.__file__).resolve()
        for optimized in (False, True):
            for args in ([], ['--bad']):
                cmd = [sys.executable, '-B'] + (['-O'] if optimized else []) + [str(script)] + args
                p = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(p.returncode, 1)
                result = json.loads(p.stdout)
                self.assertFalse(result['passed'])
                self.assertEqual(result['local_bounded_passed'], not args)
                self.assertEqual(result['pre'], result['post'])
                self.assertEqual(len(result['pre']), 3)
                for value in result['pre'].values():
                    self.assertRegex(value, r'^[0-9a-f]{64}$')

    def test_cli_missing_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'experiments/a/check.py'
            script.parent.mkdir(parents=True)
            script.write_bytes(Path(check.__file__).read_bytes())
            for source in (check.BIN, check.SRC):
                dest = root / source.relative_to(check.ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(source.read_bytes())
            p = subprocess.run([sys.executable, '-B', str(script)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            result = json.loads(p.stdout)
            self.assertFalse(result['passed'])
            self.assertFalse(result['local_bounded_passed'])
            self.assertTrue(result['errors'])
            self.assertEqual(result['pre'], result['post'])
            self.assertEqual(len(result['pre']), 3)


if __name__ == '__main__':
    unittest.main()
