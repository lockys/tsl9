import contextlib
import io
import unittest
from unittest.mock import patch
import survey as s

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.source = s.BIN.read_bytes(), s.SOURCE.read_bytes()

    def test_actual_and_every_window_bit(self):
        r = s.survey(self.data, self.source)
        self.assertEqual((r['branch']['fallthrough'], r['branch']['target']), (0x14686, 0x14696))
        for start, end, _ in s.WINDOWS:
            for bit in range((end - start) * 8):
                mutated = bytearray(self.data)
                mutated[start - s.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.subTest(start=start, bit=bit), self.assertRaises(ValueError):
                    s.survey(mutated, self.source)

    def test_signed_immediates(self):
        # Change the real B-type immediate sign bit: +20 becomes -4076.
        w = 0x00e69a63 | (1 << 31)
        ins = s.decode(w.to_bytes(4, 'little'), 0x14682)
        self.assertEqual((ins['imm'], ins['target'], ins['rs1'], ins['rs2'], ins['rd']), (-4076, 0x13696, 13, 14, None))
        self.assertEqual(s.decode((0x4721 | 0x1000).to_bytes(2, 'little'), 0)['imm'], -24)
        self.assertEqual(s.decode((0x02614683 | 0x80000000).to_bytes(4, 'little'), 0)['imm'], -2010)

    def test_bounds_and_source(self):
        for data, pc in [(b'', 0), (b'\x03\x00', 0), (b'\x1f\x00\x00\x00', 0), (b'\x00\x00', 0), (b'\x21\x47', 1)]:
            with self.assertRaises(ValueError):
                s.decode(data, pc)
        with self.assertRaises(ValueError):
            s.survey(self.data, self.source.replace(b'lbu a3, 38(sp)', b'lbu a3, 39(sp)'))

    def test_main_and_postcheck(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(s.main(), 1)
        self.assertIn('"bounded_passed": true', out.getvalue())
        self.assertIn('"passed": false', out.getvalue())
        original = s.digest
        for changed_call in (5, 6):
            count = [0]
            def changed(data):
                count[0] += 1
                return 'changed' if count[0] == changed_call else original(data)
            out = io.StringIO()
            with patch.object(s, 'digest', side_effect=changed), contextlib.redirect_stdout(out):
                self.assertEqual(s.main(), 1)
            self.assertEqual(out.getvalue(), '')

if __name__ == '__main__':
    unittest.main()
