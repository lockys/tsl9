import contextlib
import io
import json
import unittest
from unittest.mock import patch
import survey as s

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = bytearray(0x146ac - s.BASE)
        for pc, raw, length, *_ in [s.BRANCH] + s.EXPECTED:
            data[pc - s.BASE:pc - s.BASE + length] = raw.to_bytes(length, 'little')
        cls.data = bytes(data)

    def test_reference(self):
        result = s.survey(self.data)
        self.assertEqual(result['instructions'][-1]['target'], 0xd4ea)
        self.assertEqual(result['stop'], 'control transfer')

    def test_actual_field_and_opcode_mutations(self):
        cases = [(0x14682, 15, 'rs1'), (0x14682, 20, 'rs2'), (0x14682, 8, 'imm'),
                 (0x14696, 7, 'rd'), (0x14696, 4, 'imm'),
                 (0x14698, 7, 'rd'), (0x14698, 12, 'imm'),
                 (0x1469c, 7, 'rd'), (0x1469c, 15, 'rs1'), (0x1469c, 20, 'imm'),
                 (0x146a0, 7, 'rd'), (0x146a0, 2, 'rs2'),
                 (0x146a2, 7, 'rd'), (0x146a2, 2, 'imm'),
                 (0x146a4, 7, 'rd'), (0x146a4, 2, 'rs2'),
                 (0x146a6, 2, 'rs2'), (0x146a6, 9, 'imm'),
                 (0x146a8, 7, 'rd'), (0x146a8, 21, 'imm')]
        for pc, bit, field in cases:
            with self.subTest(pc=hex(pc), bit=bit):
                altered = bytearray(self.data)
                altered[pc - s.BASE + bit // 8] ^= 1 << (bit % 8)
                self.assertNotEqual(s.decode(altered, pc)[field], s.decode(self.data, pc)[field])
                with self.assertRaises(ValueError):
                    s.survey(altered)
        for pc, bit in [(0x14682, 12), (0x14696, 13), (0x14698, 2),
                        (0x1469c, 12), (0x146a0, 5), (0x146a2, 13),
                        (0x146a4, 5), (0x146a6, 13), (0x146a8, 2)]:
            with self.subTest(pc=hex(pc), bit=bit):
                altered = bytearray(self.data)
                altered[pc - s.BASE + bit // 8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    s.survey(altered)

    def test_invalid_and_limits(self):
        for data, pc, base in [(b'', 0, 0), (b'\x03\x00', 0, 0),
                               (b'\x1f\x00\x00\x00', 0, 0), (b'\x01\x00', 1, 0),
                               (b'\x00\x00', 0, 0), (b'\x02\x40', 0, 0), (b'\x02\x10', 0, 0)]:
            with self.assertRaises(s.Unsupported):
                s.decode(data, pc, base)
        self.assertTrue(s.walk(b'\x00\x00', pc=0, base=0)[1].startswith('unsupported'))
        self.assertTrue(s.walk(self.data, limit=0)[1].startswith('unsupported'))

    def test_main_hash_and_source_failures(self):
        pin = s.digest(self.data)
        class Input:
            def read_bytes(inner):
                return self.data
        bin_input, source_input = Input(), Input()
        def run(values, analysis_error=None):
            output, errors = io.StringIO(), io.StringIO()
            with patch.object(s, 'BIN', bin_input), patch.object(s, 'SOURCE', source_input), \
                 patch.object(s, 'PIN', pin), patch.object(s, 'SOURCE_PIN', 'source'), \
                 patch.object(s, 'snapshot', side_effect=values) as snapshots, \
                 contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                if analysis_error:
                    with patch.object(s, 'survey', side_effect=analysis_error):
                        self.assertEqual(s.main(), 1)
                else:
                    self.assertEqual(s.main(), 1)
                self.assertEqual([call.args[0] for call in snapshots.call_args_list],
                                 [bin_input, source_input, bin_input, source_input])
            return output.getvalue(), errors.getvalue()
        good = [pin, 'source', pin, 'source']
        stdout, stderr = run(good)
        self.assertEqual(stderr, '')
        self.assertTrue(json.loads(stdout)['bounded_passed'])
        self.assertFalse(json.loads(stdout)['passed'])
        for index, value, expected in [
            (0, OSError('secret pre'), 'BIN pre snapshot failed\n'),
            (2, OSError('secret post'), 'BIN post snapshot failed\n'),
            (0, 'changed', 'BIN pre pin mismatch\nBIN post pin mismatch\n'),
            (1, 'changed', 'source pre pin mismatch\nsource post pin mismatch\n'),
            (2, 'changed', 'BIN post pin mismatch\n'),
            (3, 'changed', 'source post pin mismatch\n'),
        ]:
            values = good.copy()
            values[index] = value
            with self.subTest(index=index, value=value):
                self.assertEqual(run(values), ('', expected))
        self.assertEqual(run(good, s.Unsupported('secret')), ('', 'analysis failed\n'))
        self.assertEqual(run([OSError('secret'), 'changed', OSError('secret'), 'changed']),
                         ('', 'BIN pre snapshot failed\nsource pre pin mismatch\n'
                              'BIN post snapshot failed\nsource post pin mismatch\n'))

if __name__ == '__main__':
    unittest.main()
