import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import survey


def fixture():
    return bytes(0x1465c-survey.BASE) + survey.CALL + survey.WINDOW

class Tests(unittest.TestCase):
    def test_real_normal_and_optimized(self):
        for flag in ('-B', '-O'):
            p = subprocess.run([sys.executable, flag, str(Path(survey.__file__))], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            r = json.loads(p.stdout)
            self.assertTrue(r['bounded_passed'], r)
            self.assertFalse(r['passed'])
            self.assertEqual(len(r['instructions']), 9)
            self.assertEqual(r['instructions'][-1]['target'], 0x82a8)

    def test_mutated_encoded_fields(self):
        data = fixture()
        # Actual opcode, rd, rs1, immediate, and store rs2 encoding bits.
        for pc, byte, mask, field, expected in [(survey.START,0,4,'type',None), (survey.START,0,128,'rd',14), (survey.START,1,128,'rs1',3), (survey.START,2,16,'imm',43), (0x14672,2,16,'rs2',14)]:
            b = bytearray(data); b[pc-survey.BASE+byte] ^= mask
            if expected is None:
                with self.assertRaises(survey.Unsupported): survey.decode(b, pc)
            else:
                self.assertEqual(survey.decode(b, pc)[field], expected)
            with self.assertRaisesRegex(ValueError, 'window pin'): survey.survey(b)
        for pos in range(len(survey.CALL) + len(survey.WINDOW)):
            for bit in range(8):
                b = bytearray(data); b[0x1465c-survey.BASE+pos] ^= 1 << bit
                with self.assertRaises(ValueError): survey.survey(b)

    def test_truncation_and_unsupported(self):
        for n in range(len(survey.WINDOW)):
            self.assertTrue(survey.walk(survey.WINDOW[:n], survey.START, survey.START)[1].startswith('unsupported'))
        self.assertTrue(survey.walk(b'\x00\x00', 0, 0)[1].startswith('unsupported'))
        self.assertTrue(survey.walk(survey.WINDOW, survey.START, survey.START, 1)[1].startswith('unsupported'))

    def test_posthash_no_leak(self):
        for changed in ('bin', 'source'):
            with tempfile.TemporaryDirectory() as d:
                b, s = Path(d)/'bin', Path(d)/'source'
                b.write_bytes(fixture()); s.write_bytes(b'original')
                def tamper(data):
                    (b if changed == 'bin' else s).write_bytes(b'changed')
                    return {'secret': 'must not leak'}
                out = io.StringIO()
                with mock.patch.multiple(survey, BIN=b, SOURCE=s, PIN=survey.digest(fixture()), survey=tamper), contextlib.redirect_stdout(out):
                    self.assertEqual(survey.main(), 1)
                self.assertEqual(json.loads(out.getvalue()), {'bounded_passed': False, 'passed': False, 'error': ('BIN' if changed == 'bin' else 'source') + ' posthash mismatch'})

if __name__ == '__main__':
    unittest.main()
