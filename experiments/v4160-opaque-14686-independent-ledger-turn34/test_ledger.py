import contextlib
import io
import json
import unittest
from unittest.mock import patch

import ledger


class LedgerTest(unittest.TestCase):
    def test_actual_inputs_and_full_records(self):
        inputs = ledger.read_inputs()
        self.assertEqual(ledger.hashes(inputs), ledger.PINS)
        self.assertEqual(ledger.survey(*inputs)['records'], ledger.EXPECTED)

    def test_encoded_field_mutations(self):
        cases = [
            (0, 7, 4, 14), (0, 15, 5, 3), (0, 20, 7, 44),
            (4, 7, 4, 15), (4, 20, 7, 45),
            (8, 7, 4, 14), (8, 2, 7, 9),
            (10, 7, 4, 14), (10, 2, 6, 15),
            (12, 7, 4, 14), (12, 15, 5, 14), (12, 20, 7, 1022),
        ]
        for offset, bit, field, expected in cases:
            with self.subTest(offset=offset, bit=bit):
                data = bytearray(ledger.WINDOW[offset:])
                data[bit // 8] ^= 1 << (bit % 8)
                record = ledger.decode(data, ledger.START + offset)
                self.assertEqual(record[field], expected)
                if offset in (0, 4):
                    self.assertEqual(record[8], ('load', 8, 'unsigned', record[5], record[7]))

    def test_signed_immediate_and_rejection(self):
        word = (0xfff << 20) | (2 << 15) | (4 << 12) | (15 << 7) | 3
        rec = ledger.decode(word.to_bytes(4, 'little'), ledger.START)
        self.assertEqual((rec[7], rec[8]), (-1, ('load', 8, 'unsigned', 2, -1)))
        for data in (b'', b'\x83', b'\x83\x47', b'\x83\x47\xd1', b'\x00\x00', b'\x1f\x00\x00\x00', b'\x13\x00\x00\x00'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                ledger.decode(data, ledger.START)
        with self.assertRaises(ValueError):
            ledger.decode(ledger.WINDOW, ledger.START + 1)

    def test_fail_closed_no_partial_result(self):
        good = ledger.read_inputs()
        bad_bin = (good[0] + b'!', good[1])
        bad_source = (good[0], good[1] + b'!')
        for reads in ((bad_bin, good, good), (good, bad_source, good), (good, good, bad_bin), (good, good, bad_source)):
            with self.subTest(reads=[ledger.hashes(x) for x in reads]), patch.object(ledger, 'read_inputs', side_effect=reads):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(ledger.main(), 1)
                text = out.getvalue()
                if text:
                    result = json.loads(text)
                    self.assertFalse(result['passed'])
                    self.assertFalse(result['bounded_passed'])
                    self.assertNotIn('records', result)

    def test_normal_output_global_false(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ledger.main(), 1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['passed'])
        self.assertTrue(result['bounded_passed'])


if __name__ == '__main__':
    unittest.main()
