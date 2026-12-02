import contextlib
import io
import unittest
from unittest.mock import patch
import survey as s

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.BIN.read_bytes()

    def test_ledger(self):
        r = s.survey(self.data)
        self.assertEqual(r['instructions'][-1]['target'], 0x14696)
        self.assertEqual(s.digest(self.data), s.PIN)
        self.assertEqual(s.snapshot(s.SOURCE), s.SOURCE_PIN)

    def mutated(self, pc, bit):
        data = bytearray(self.data)
        data[pc - s.BASE + bit // 8] ^= 1 << (bit % 8)
        return data

    def test_real_field_bits(self):
        # Each flipped bit is inside a real instruction field, not a byte placeholder.
        for pc, bit, field in [(0x1467a, 7, 'rd'), (0x1467a, 15, 'rs1'),
                               (0x1467a, 20, 'imm'), (0x1467e, 7, 'rd'),
                               (0x1467e, 2, 'imm'), (0x14682, 15, 'rs1'),
                               (0x14682, 20, 'rs2'), (0x14682, 8, 'imm'),
                               (0x14676, 7, 'rd'), (0x14676, 21, 'imm')]:
            with self.subTest(pc=pc, bit=bit):
                altered = self.mutated(pc, bit)
                self.assertNotEqual(s.decode(altered, pc)[field], s.decode(self.data, pc)[field])
                with self.assertRaises(ValueError):
                    s.survey(altered)
        for pc, bit in [(0x1467a, 2), (0x1467e, 13), (0x14682, 12), (0x14676, 2)]:
            with self.subTest(pc=pc, bit=bit):
                altered = self.mutated(pc, bit)
                with self.assertRaises(ValueError):
                    s.survey(altered)

    def test_bounds(self):
        for data, pc, base in [(b'', 0, 0), (b'\x03\x00', 0, 0), (b'\x1f\x00\x00\x00', 0, 0), (b'\x01\x00', 1, 0), (b'\x01\x00', 0, 2), (b'\x00\x00', 0, 0)]:
            with self.assertRaises(s.Unsupported):
                s.decode(data, pc, base)
        self.assertTrue(s.walk(self.data, limit=0)[1].startswith('unsupported'))
        self.assertTrue(s.walk(b'\x00\x00', pc=0, base=0)[1].startswith('unsupported'))

    def test_main_and_posthash_failure_silent(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(s.main(), 1)
        self.assertIn('"bounded_passed": true', output.getvalue())
        self.assertIn('"passed": false', output.getvalue())
        for values in [(s.PIN, s.SOURCE_PIN, 'changed', s.SOURCE_PIN),
                       (s.PIN, s.SOURCE_PIN, s.PIN, 'changed'),
                       (s.PIN, s.SOURCE_PIN, OSError('post'))]:
            output = io.StringIO()
            with patch.object(s, 'snapshot', side_effect=values), contextlib.redirect_stdout(output):
                self.assertEqual(s.main(), 1)
            self.assertEqual(output.getvalue(), '')

if __name__ == '__main__':
    unittest.main()
