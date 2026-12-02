import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

import ledger


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = ledger.BIN.read_bytes()
        cls.source = ledger.SOURCE.read_bytes()

    def test_actual_pins_and_ledger(self):
        _, pins = ledger.pins()
        self.assertEqual(pins, {'binary': 'ok', 'source': 'ok'})
        self.assertEqual(ledger.survey(self.binary, self.source)['records'], ledger.EXPECTED)

    def test_mutated_instruction_fields_and_guard(self):
        # Real bit flips change specific operands, not merely a precomputed digest.
        cases = [(0x1471a, 2, 7, 4, 14), (0x1471c, 4, 20, 7, 15),
                 (0x14720, 2, 2, 7, 19), (0x14722, 2, 2, 7, 19),
                 (0x14724, 2, 2, 7, 19), (0x14726, 2, 2, 6, 15),
                 (0x14728, 2, 2, 6, 14), (0x1472a, 4, 20, 6, 11),
                 (0x1472e, 2, 2, 7, 28), (0x14730, 2, 6, 7, 52),
                 (0x14732, 4, 20, 7, 209), (0x14736, 2, 2, 6, 8),
                 (0x14738, 4, 21, 9, 0x8a54)]
        for pc, size, bit, field, expected in cases:
            with self.subTest(pc=hex(pc)):
                offset = pc - ledger.BASE
                changed = bytearray(self.binary)
                changed[offset + bit // 8] ^= 1 << (bit % 8)
                row = ledger.decode(changed[offset:offset+size], pc)
                self.assertEqual(row[field], expected)
                with self.assertRaises(ValueError):
                    ledger.survey(changed, self.source)

    def test_prior_source_and_unsupported(self):
        changed = bytearray(self.binary)
        changed[0x14716-ledger.BASE] ^= 0x80
        with self.assertRaises(ValueError): ledger.survey(changed, self.source)
        with self.assertRaises(ValueError): ledger.survey(self.binary, self.source.replace(b'c.lwsp a5, 72(sp)', b'c.lwsp a5, 68(sp)'))
        for raw in (b'', b'\x03\x00', b'\x00\x00', b'\x02\x80', b'\xff\xff\xff\xff'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): ledger.decode(raw, 0x1471a)

    def test_cli_and_unknown_argument(self):
        for args in ([], ['--unknown']):
            p = subprocess.run([sys.executable, '-B', str(ledger.Path(ledger.__file__)), *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            result = json.loads(p.stdout)
            self.assertFalse(result['passed'])
            self.assertEqual(result['bounded_passed'], not args)
            self.assertEqual(result['pin_status']['post'], {'binary':'ok','source':'ok'})

    def test_post_pin_failure_suppresses_rows(self):
        ok = {'binary':'ok', 'source':'ok'}
        with mock.patch.object(ledger, 'pins', side_effect=[([self.binary,self.source], ok), ([None,None], {'binary':'drift','source':'ok'})]), mock.patch.object(sys, 'argv', ['ledger.py']), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(ledger.main(), 1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['bounded_passed'])
        self.assertNotIn('records', result)
        self.assertIn('post-pin failure', result['errors'])


if __name__ == '__main__':
    unittest.main()
