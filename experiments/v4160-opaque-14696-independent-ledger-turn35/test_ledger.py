import contextlib
import io
import json
import unittest
from unittest.mock import patch
import ledger


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary, cls.source = ledger.read_inputs()

    def test_actual_and_every_window_bit_guard(self):
        self.assertEqual(ledger.survey(self.binary, self.source)['records'], ledger.EXPECTED)
        for bit in range(len(ledger.WINDOW) * 8):
            data = bytearray(self.binary)
            data[ledger.START-ledger.BASE + bit//8] ^= 1 << (bit % 8)
            with self.subTest(bit=bit), self.assertRaises(ValueError):
                ledger.survey(data, self.source)

    def test_source_marker_guard(self):
        with self.assertRaises(ValueError):
            ledger.survey(self.binary, self.source.replace(b'c.lwsp a4, 68(sp)', b'c.lwsp a4, 64(sp)'))

    def test_sign_shift_and_unknown(self):
        self.assertEqual(ledger.decode((0xfff00093).to_bytes(4,'little'),0)[7], -1)
        self.assertEqual(ledger.decode((0x800000ef).to_bytes(4,'little'),0)[7], -1048576)
        self.assertEqual(ledger.decode((0x07fe).to_bytes(2,'little'),0)[7], 31)
        for raw in (b'\x00\x00', b'\x7f\x00\x00\x00', b'\x13\x00'):
            with self.assertRaises(ValueError):
                ledger.decode(raw,0)

    def test_pre_snapshot_post_pins(self):
        valid = (self.binary, self.source)
        bad = (self.binary + b'X', self.source)
        for inputs in ([bad, valid], [valid, bad, valid], [valid, valid, bad]):
            with self.subTest(inputs=len(inputs)), patch.object(ledger,'read_inputs',side_effect=inputs), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(ledger.main(),1)
                self.assertFalse(json.loads(output.getvalue())['bounded_passed'])
        with patch.object(ledger,'read_inputs',return_value=valid), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(ledger.main(),1)
            result = json.loads(output.getvalue())
            self.assertTrue(result['bounded_passed'])
            self.assertFalse(result['passed'])


if __name__ == '__main__':
    unittest.main()
