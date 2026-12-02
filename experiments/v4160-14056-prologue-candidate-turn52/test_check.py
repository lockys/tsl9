import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import check

class TestWitness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bin = check.BIN.read_bytes()
        cls.src = check.SRC.read_bytes()
        cls.c = check.CANDIDATE.read_bytes()

    def test_baseline(self):
        check.verify(self.bin, self.src, self.c)
        self.assertEqual(check.decode(self.bin[0xc056:0xc062]), check.EXPECTED)

    def test_candidate_semantic_mutations(self):
        pairs = [(b'frame + 184, s0', b'frame + 180, s0'),
                 (b'frame + 184, s0', b'frame + 184, s1'),
                 (b'UINTMAX_C(192)', b'UINTMAX_C(191)'),
                 (b'v >> 24', b'v >> 16'),
                 (b'put32le(frame + 188, ra);\n    put32le(frame + 172, s3);',
                  b'put32le(frame + 172, s3);\n    put32le(frame + 188, ra);')]
        for old, new in pairs:
            with self.subTest(old=old):
                self.assertIn(old, self.c)
                with self.assertRaisesRegex(ValueError, 'candidate structure'):
                    check.check_candidate(self.c.replace(old, new, 1))

    def test_source_and_binary_bit_mutations(self):
        b = bytearray(self.bin); b[0xc056] ^= 1
        with self.assertRaisesRegex(ValueError, 'BIN identity'):
            check.check_binary(bytes(b))
        s = bytearray(self.src); s[s.index(b'184(sp)')] ^= 1
        with self.assertRaisesRegex(ValueError, 'target source identity'):
            check.check_target_source(bytes(s))
        for i in range(12):
            mutated = bytearray(self.bin[0xc056:0xc062]); mutated[i] ^= 1
            try:
                decoded = check.decode(mutated)
            except ValueError:
                continue
            self.assertNotEqual(decoded, check.EXPECTED)

    def test_cli(self):
        paths = [check.BIN, check.SRC, check.CANDIDATE]
        for optimized in (False, True):
            for args in ([], ['--bad']):
                with self.subTest(optimized=optimized, args=args):
                    before = {str(p): check.digest(p.read_bytes()) for p in paths}
                    cmd = [sys.executable, '-B'] + (['-O'] if optimized else [])
                    p = subprocess.run(cmd + [str(check.HERE / 'check.py'), *args], capture_output=True, text=True)
                    after = {str(p): check.digest(p.read_bytes()) for p in paths}
                    self.assertEqual(p.returncode, 1)
                    result = json.loads(p.stdout)
                    self.assertFalse(result['passed'])
                    self.assertEqual(result['local_bounded_passed'], not args)
                    self.assertEqual(before, after)
                    self.assertEqual(result['pre'], before)
                    self.assertEqual(result['post'], after)

    def test_cli_candidate_missing_directive_newline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            here = root / 'experiments' / 'witness'
            here.mkdir(parents=True)
            script = here / 'check.py'
            script.write_bytes((check.HERE / 'check.py').read_bytes())
            paths = [root / check.BIN.relative_to(check.ROOT),
                     root / check.SRC.relative_to(check.ROOT), here / 'candidate.c']
            marker = b'#endif\n\n/* The caller provides a 192-byte frame and disjoint output storage. */\n'
            self.assertIn(marker, self.c)
            mutated = self.c.replace(marker, b'#endif ', 1)
            for path, data in zip(paths, [self.bin, self.src, mutated]):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            for optimized in (False, True):
                before = {str(p): check.digest(p.read_bytes()) for p in paths}
                cmd = [sys.executable, '-B'] + (['-O'] if optimized else [])
                p = subprocess.run(cmd + [str(script)], capture_output=True, text=True)
                after = {str(p): check.digest(p.read_bytes()) for p in paths}
                self.assertEqual(p.returncode, 1)
                result = json.loads(p.stdout)
                self.assertFalse(result['passed'])
                self.assertFalse(result['local_bounded_passed'])
                self.assertIn('candidate structure', result['error'])
                self.assertEqual(before, after)
                self.assertEqual(result['pre'], before)
                self.assertEqual(result['post'], after)

if __name__ == '__main__':
    unittest.main()
