import contextlib
import io
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

P = runpy.run_path(str(Path(__file__).with_name('proof.py')))

class ProofTests(unittest.TestCase):
    def test_real_reference(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = P['main']()
        result = json.loads(out.getvalue())
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertTrue(result['local_checks_passed'])
        self.assertFalse(result['global_passed'])
        self.assertEqual(result['pre'], result['post'])
        self.assertEqual(len(result['direct_mutations_rejected']), len(P['CHECKS']))

    def test_bad_digest_fails_closed(self):
        snapshot = P['snapshot']()
        snapshot['sha256'] = '0' * 64
        out = io.StringIO()
        with patch.dict(P['main'].__globals__, {'snapshot': lambda: snapshot}), contextlib.redirect_stdout(out):
            code = P['main']()
        result = json.loads(out.getvalue())
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertFalse(result['global_passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertEqual(result['pre'], result['post'])

    def test_cli_isolated_normal_and_optimized(self):
        for flags in (('-I', '-B'), ('-I', '-OB')):
            with self.subTest(flags=flags):
                proc = subprocess.run([sys.executable, *flags, str(Path(__file__).with_name('proof.py'))],
                                      capture_output=True, text=True)
                result = json.loads(proc.stdout)
                self.assertEqual(proc.returncode, 1)
                self.assertFalse(result['passed'])
                self.assertFalse(result['global_passed'])
                self.assertTrue(result['local_checks_passed'])
                self.assertEqual(result['pre'], result['post'])

    def test_post_snapshot_on_failure_and_changed_reference(self):
        before = P['snapshot']()
        after = dict(before, actual_read_bytes='00' + before['actual_read_bytes'][2:])
        out = io.StringIO()
        with patch.dict(P['main'].__globals__, {'snapshot': iter([before, after]).__next__,
                                               'verify_window': lambda window: ['forced']}), contextlib.redirect_stdout(out):
            self.assertEqual(P['main'](), 1)
        result = json.loads(out.getvalue())
        self.assertEqual(result['pre'], before)
        self.assertEqual(result['post'], after)
        self.assertIn('reference changed', result['post_error'])
        self.assertFalse(result['local_checks_passed'])

    def test_jalr_real_fields_and_direct_mutation(self):
        window = bytes.fromhex(P['snapshot']()['actual_read_bytes'])
        pos = 0x1205e - P['START']
        raw = bytearray(window[pos:pos+2])
        expected = (2, 4, 1, 15, 0, 0x1205e, 2, 1)
        self.assertEqual(P['decode']('cr', raw, 0x1205e), expected)
        raw[0] ^= 4
        self.assertNotEqual(P['decode']('cr', raw, 0x1205e), expected)

    def test_actual_decoder_rejects_mutated_branch(self):
        raw = bytes.fromhex(P['snapshot']()['actual_read_bytes'])
        pos = 0x120a4 - P['START']
        branch = bytearray(raw[pos:pos+4])
        self.assertEqual(P['decode']('b', branch, 0x120a4)[-1], 0x12046)
        branch[1] ^= 1
        self.assertNotEqual(P['decode']('b', branch, 0x120a4)[-1], 0x12046)
        altered = bytearray(raw)
        altered[pos:pos+4] = branch
        self.assertIn('0x120a4', P['verify_window'](altered))

if __name__ == '__main__':
    unittest.main()
