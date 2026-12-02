import contextlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest import mock

import verify_graph as v


class GraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = v.base.CANDIDATE.read_text(encoding='ascii')
        cls.data = v.base.BIN.read_bytes()

    def test_01_graph(self):
        self.assertEqual(v.verify(self.source, self.data), v.EXPECTED)

    def test_02_candidate_graph_mutations(self):
        edits = [
            ('e->target = UINT32_C(0x81aa)', 'e->target = UINT32_C(0x81ab)'),
            ('UINT32_C(0x14198) : UINT32_C(0x14108)', 'UINT32_C(0x14196) : UINT32_C(0x14108)'),
            ('returned_a0 != 0u ? READY_9EF0', 'returned_a0 == 0u ? READY_9EF0'),
            ('returned_a0 != 0u ? READY_9EF0 : READY_FINAL', 'returned_a0 != 0u ? READY_FINAL : READY_9EF0'),
        ]
        for old, new in edits:
            with self.subTest(old=old):
                self.assertEqual(self.source.count(old), 1)
                with self.assertRaisesRegex(ValueError, 'graph mismatch: candidate'):
                    v.verify(self.source.replace(old, new), self.data)

    def test_03_raw_bit_mutations(self):
        for pc, bit in ((0x14194, 21), (0x14104, 7), (0x14198, 12),
                        (0x14108, 7), (0x1419c, 21), (0x1410a, 2)):
            with self.subTest(pc=hex(pc), bit=bit):
                data = bytearray(self.data)
                data[pc - v.base.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.assertRaisesRegex(ValueError, 'graph mismatch: BIN fields'):
                    v.verify(self.source, data)

    def test_03a_destination_fields_and_repin(self):
        cases = {
            0x14114: (2, 7, 12, 13), 0x14116: (7, 12, 15, 20, 31),
            0x1411a: (2, 7, 12, 13), 0x1411c: (7, 12, 21, 31),
            0x141a0: (7, 12, 15, 20, 31), 0x141a4: (2, 7, 12, 13),
            0x141a6: (7, 12, 21, 31), 0x1410a: (2, 7, 12),
            0x1419a: (2, 7, 12), 0x1410c: (7, 21, 31),
            0x1419c: (7, 21, 31), 0x14110: (7, 21, 31),
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'mutant.bin'
            for pc, bits in cases.items():
                for bit in bits:
                    with self.subTest(pc=hex(pc), bit=bit):
                        data = bytearray(self.data)
                        data[pc - v.base.BASE + bit // 8] ^= 1 << (bit % 8)
                        path.write_bytes(data)
                        with mock.patch.object(v.base, 'BIN', path), mock.patch.object(v.base, 'PIN', v.record(data)['sha256']), contextlib.redirect_stdout(io.StringIO()) as out:
                            self.assertEqual(v.main([]), 1)
                        report = json.loads(out.getvalue())
                        self.assertFalse(report['passed'])
                        self.assertFalse(report['local_checks_passed'])
                        self.assertTrue(any('graph mismatch: BIN fields' in e for e in report['errors']))
                        self.assertEqual(report['input_before'], report['input_analyzed'])
                        self.assertEqual(report['input_after'], report['input_analyzed'])

    def test_04_grammar_fail_closed(self):
        for source in (self.source.replace('return CALL;', 'return CALL + 0;', 1),
                       self.source.replace('READY_81AA', 'READY_81\\\nAA', 1),
                       self.source.replace('#include', '#define X 1\n#include', 1)):
            with self.subTest(source=source[:40]):
                with self.assertRaises(ValueError):
                    v.verify(source, self.data)

    def test_05_cli(self):
        proc = subprocess.run([sys.executable, '-B', str(v.__file__)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        out = json.loads(proc.stdout)
        self.assertFalse(out['passed'])
        self.assertTrue(out['local_checks_passed'])
        self.assertEqual(out['input_before'], out['input_analyzed'])
        self.assertEqual(out['input_after'], out['input_analyzed'])

    def test_06_finally_on_failure(self):
        with mock.patch.object(v, 'verify', side_effect=ValueError('injected')), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(v.main([]), 1)
        report = json.loads(out.getvalue())
        self.assertFalse(report['local_checks_passed'])
        self.assertEqual(report['input_before'], report['input_after'])
        self.assertIn('injected', report['errors'])


if __name__ == '__main__':
    unittest.main()
