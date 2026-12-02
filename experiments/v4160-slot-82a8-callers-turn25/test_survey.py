import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('survey', HERE / 'survey.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class SurveyTests(unittest.TestCase):
    def test_extremes_and_wrap(self):
        # Explicit instruction words for independently calculated endpoint immediates.
        self.assertEqual(s.decode_jal(0x800000ef, 0x100000), (0, 1))
        self.assertEqual(s.decode_jal(0x7ffff0ef, 0), (0xffffe, 1))
        self.assertEqual(s.decode_jal(0x002000ef, 0xfffffffe), (0, 1))
        self.assertEqual(s.decode_cjal  # CJ sign and all other offset bits
                         (0x3001, 0x800), (0, 1))
        self.assertEqual(s.decode_cjal(0x2ffd, 0), (0x7fe, 1))
        self.assertEqual(s.decode_cjal(0x2009, 0xfffffffe), (0, 1))

    def test_actual_bin_mutations(self):
        data = s.BIN.read_bytes()
        self.assertEqual(len(data), s.SIZE)
        self.assertEqual(hashlib.sha256(data).hexdigest(), s.SHA)
        rows = s.scan(data)
        self.assertEqual(len(rows), 31)
        self.assertEqual({r['pc'] for r in rows} & {'0x145e2', '0x14632', '0x1465c'},
                         {'0x145e2', '0x14632', '0x1465c'})
        for row in rows:
            off = int(row['pc'], 16) - s.BASE
            for bit in (0, 21):  # opcode or immediate, on actual candidate bytes
                mutant = bytearray(data)
                mutant[off + bit // 8] ^= 1 << (bit % 8)
                word = int.from_bytes(mutant[off:off + 4], 'little')
                decoded = s.decode_jal(word, int(row['pc'], 16))
                self.assertTrue(decoded is None or decoded[0] != s.TARGET)
        # Mutate real BIN C.JAL-looking halfwords, whether or not they target 82a8.
        halves = [(i, int.from_bytes(data[i:i+2], 'little'))
                  for i in range(0, len(data)-1, 2)
                  if int.from_bytes(data[i:i+2], 'little') & 0xe003 == 0x2001]
        self.assertTrue(halves)
        for off, half in halves:
            original = s.decode_cjal(half, s.BASE + off)
            self.assertIsNone(s.decode_cjal(half ^ 1, s.BASE + off))
            self.assertNotEqual(s.decode_cjal(half ^ 8, s.BASE + off)[0], original[0])
        self.assertEqual(s.BIN.read_bytes(), data)

    def test_cli_both_modes(self):
        before = s.BIN.read_bytes()
        for flags in (['-B'], ['-B', '-O']):
            p = subprocess.run([sys.executable, *flags, str(HERE / 'survey.py')], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            result = json.loads(p.stdout)
            self.assertFalse(result['passed'])
            self.assertTrue(result['bounded_checks_passed'])
            self.assertTrue(result['pre_post_identical'])
            self.assertEqual(len(result['candidates']), 31)
        self.assertEqual(s.BIN.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
