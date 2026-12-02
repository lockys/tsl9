import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

import verify_composition as v


class CompositionTests(unittest.TestCase):
    def test_indexed_candidate_mutations(self):
        source = v.CANDIDATE.read_text(encoding='ascii')
        mutations = [
            ('WAIT_92F2', 'WAIT_92F3'),
            ('0x14184', '0x14186'),
            ('0xff', '0xfe'),
            ('returned_a0 != 0u', 'returned_a0 == 0u'),
            ('READY_E20C : READY_FINAL', 'READY_FINAL : READY_E20C'),
            ('0x13f66', '0x13f64'),
        ]
        v.structure_guard(source)
        for index, (old, new) in enumerate(mutations):
            with self.subTest(index=index):
                self.assertIn(old, source)
                with self.assertRaises(ValueError):
                    v.structure_guard(source.replace(old, new, 1))

    def test_indexed_raw_mutations(self):
        data = v.BIN.read_bytes()
        for index, (pc, expected) in enumerate(v.CONTROL.items()):
            with self.subTest(index=index, pc=hex(pc)):
                v.check_control(data, pc, expected)
                changed = bytearray(data)
                changed[pc - v.BASE] ^= 4
                with self.assertRaises(ValueError):
                    v.check_control(changed, pc, expected)
        for index, (pc, expected) in enumerate(v.OPERANDS.items()):
            with self.subTest(index=index, pc=hex(pc)):
                v.check_operand(data, pc, expected)
                changed = bytearray(data)
                changed[pc - v.BASE] ^= 1
                with self.assertRaises(ValueError):
                    v.check_operand(changed, pc, expected)

    def test_fail_closed_and_snapshot_on_error(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(v.main(['bad']), 1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertEqual(result['input_before'], result['input_after'])

    def test_missing_input_fails(self):
        out = io.StringIO()
        with mock.patch.object(v, 'BIN', v.BIN.with_name('missing.bin')):
            with contextlib.redirect_stdout(out):
                self.assertEqual(v.main([]), 1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertFalse(result['checks']['inputs_unchanged'])

    def test_aba_analysis_bytes_rejected_and_all_posthashes_attempted(self):
        for changed in ('bin', 'candidate'):
            with self.subTest(changed=changed):
                originals = {v.BIN: b'A' * 76800, v.CANDIDATE: b'candidate A'}
                paths = {'bin': v.BIN, 'candidate': v.CANDIDATE}
                reads = {path: 0 for path in originals}

                def read_bytes(path):
                    reads[path] += 1
                    return b'B' * 76800 if path == paths[changed] and reads[path] == 2 else originals[path]

                out = io.StringIO()
                with mock.patch.object(type(v.BIN), 'read_bytes', read_bytes), \
                     mock.patch.object(v, 'PIN', v.hashlib.sha256(b'B' * 76800 if changed == 'bin' else originals[v.BIN]).hexdigest()), \
                     mock.patch.object(v, 'structure_guard'), mock.patch.object(v, 'check_control'), \
                     mock.patch.object(v, 'check_fields'), mock.patch.object(v, 'control_mutations'), \
                     mock.patch.object(v, 'negative_controls'), contextlib.redirect_stdout(out):
                    self.assertEqual(v.main([]), 1)
                result = json.loads(out.getvalue())
                self.assertEqual(reads, {v.BIN: 3, v.CANDIDATE: 3})
                self.assertEqual(result['input_before'], result['input_after'])
                self.assertNotEqual(result['input_analyzed'][changed], result['input_after'][changed])
                self.assertFalse(result['checks']['inputs_unchanged'])
                self.assertFalse(result['local_checks_passed'])
                self.assertFalse(result['passed'])

    def test_cli_exit(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                proc = subprocess.run([sys.executable, '-B', *flags, str(v.Path(v.__file__))],
                                      capture_output=True, text=True, check=False)
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertFalse(json.loads(proc.stdout)['passed'])

    def test_normal_is_still_globally_failed(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(v.main([]), 1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['passed'])
        self.assertTrue(result['local_checks_passed'], result['errors'])


if __name__ == '__main__':
    unittest.main()
