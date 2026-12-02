import contextlib
import io
import json
import sys
import unittest
from unittest.mock import patch
import ledger


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary, cls.source = ledger.read_inputs()

    def test_reference(self):
        result = ledger.survey(self.binary, self.source)
        self.assertEqual(result['records'], ledger.EXPECTED)
        self.assertEqual(result['preceding_jal'][-1], 0xd4e0)
        self.assertEqual(result['records'][-1][-1], 0x1008a)

    def test_semantic_mutations(self):
        reg = {7:1,8:2,9:4,10:8,11:16}
        rs1 = {15:1,16:2,17:4,18:8,19:16}
        imm12 = {20:1,21:2,22:4,23:8,24:16,25:32,26:64,27:128,28:256,29:512,30:1024,31:-2048}
        cases = [
            (0, {'rd':reg, 'rs1':rs1, 'imm':imm12}),
            (1, {'rd':reg, 'rs1':rs1, 'imm':{20:1,21:2,22:4,23:8,24:16}}),
            (2, {'rd':reg, 'imm':{2:64,3:128,4:4,5:8,6:16,12:32}}),
            (3, {'rd':reg, 'imm':{2:4096,3:8192,4:16384,5:32768,6:65536,12:-131072}}),
            (4, {'rd':reg, 'rs1':rs1, 'imm':imm12}),
            (5, {'both':{7:1,8:2,9:4}, 'rs2':{2:1,3:2,4:4}}),
            (6, {'both':{7:1,8:2,9:4}, 'rs2':{2:1,3:2,4:4}}),
            (7, {'rs2':{2:1,3:2,4:4,5:8,6:16}, 'imm':{7:64,8:128,9:4,10:8,11:16,12:32}}),
            (8, {'rd':reg, 'imm':{12:4096,13:8192,14:16384,15:32768,16:65536,17:131072,18:262144,19:524288,20:2048,21:2,22:4,23:8,24:16,25:32,26:64,27:128,28:256,29:512,30:1024,31:-1048576}}),
        ]
        indices = {'rd':(4,), 'rs1':(5,), 'rs2':(6,), 'both':(4,5), 'imm':(7,)}
        for index, fields in cases:
            base = ledger.EXPECTED[index]
            pc, raw, length = base[:3]
            for field, bits in fields.items():
                for bit, weight in bits.items():
                    changed = raw ^ (1 << bit)
                    expected = list(base)
                    expected[1] = changed
                    delta = -weight if raw & (1 << bit) else weight
                    for i in indices[field]:
                        expected[i] += delta
                    if field == 'imm' and expected[8] is not None:
                        expected[8] = (*expected[8][:3], expected[7])
                    if field == 'imm' and expected[9] is not None:
                        expected[9] = (pc + expected[7]) & 0xffffffff
                    with self.subTest(pc=hex(pc), field=field, bit=bit):
                        if index == 3 and field == 'rd' and expected[4] in (0, 2):
                            with self.assertRaises(ValueError):
                                ledger.decode(changed.to_bytes(length, 'little'), pc)
                        else:
                            self.assertEqual(ledger.decode(changed.to_bytes(length, 'little'), pc), tuple(expected))
                        binary = bytearray(self.binary)
                        offset = pc - ledger.BASE
                        binary[offset:offset+length] = changed.to_bytes(length, 'little')
                        with self.assertRaises(ValueError):
                            ledger.survey(binary, self.source)

    def test_fail_closed(self):
        for raw in (b'', b'\x00\x00', b'\x7f\x00\x00\x00', b'\x13\x00', b'\x02\x40'):
            with self.assertRaises(ValueError):
                ledger.decode(raw, 0)
        altered = bytearray(self.binary)
        altered[0x146fc-ledger.BASE] ^= 1
        with self.assertRaises(ValueError):
            ledger.survey(altered, self.source)
        target_lines = [('"' + x + r'\n"').encode() for x in ledger.TARGET]
        for index, instruction in enumerate(ledger.TARGET):
            changed = target_lines.copy()
            changed[index] = changed[index].replace(b'"', b'"changed ', 1)
            original = b'\n'.join(b'        ' + x for x in target_lines)
            replacement = b'\n'.join(b'        ' + x for x in changed)
            self.assertEqual(self.source.count(original), 1)
            with self.subTest(instruction=instruction), self.assertRaisesRegex(ValueError, 'source instruction block mismatch'):
                ledger.survey(self.binary, self.source.replace(original, replacement, 1))
        block = ledger.MARKER + ledger.TARGET
        duplicate = b'\n'.join(('"' + x + r'\n"').encode() for x in block)
        with self.assertRaises(ValueError):
            ledger.survey(self.binary, self.source + b'\n' + duplicate)

    def test_source_delimiters(self):
        block = [('"' + instruction + r'\n"').encode() for instruction in ledger.MARKER + ledger.TARGET]
        lines = self.source.splitlines(keepends=True)
        starts = [i for i in range(len(lines)) if [line.strip() for line in lines[i:i+len(block)]] == block]
        self.assertEqual(len(starts), 1)
        for index, original in enumerate(block):
            for name, changed in (
                ('opening quote', original[1:]),
                ('ending quote', original[:-1]),
                ('escape backslash', original[:-3] + original[-2:]),
                ('escape n', original[:-2] + original[-1:]),
            ):
                mutated = lines.copy()
                line_index = starts[0] + index
                mutated[line_index] = mutated[line_index].replace(original, changed, 1)
                with self.subTest(instruction=original, missing=name):
                    with self.assertRaisesRegex(ValueError, 'source instruction block mismatch'):
                        ledger.survey(self.binary, b''.join(mutated))

    def test_pins_and_cli(self):
        valid = [self.binary, self.source]
        ok = {'binary':'ok', 'source':'ok'}
        for args in (['ledger'], ['ledger','--help']):
            with patch.object(sys, 'argv', args), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ledger.main(), 1)
                result = json.loads(out.getvalue())
                self.assertFalse(result['passed'])
                self.assertEqual(result['bounded_passed'], len(args) == 1)
                self.assertEqual(result['pin_status'], {'pre':ok, 'post':ok})
        for phase in (0, 1):
            for bad in ({'binary':'drift', 'source':'drift'}, {'binary':'unreadable: missing', 'source':'drift'}, {'binary':'drift', 'source':'unreadable: missing'}):
                seq = [(valid, ok), (valid, ok)]
                seq[phase] = (valid, bad)
                with patch.object(ledger, 'pin_status', side_effect=seq), patch.object(sys, 'argv', ['ledger']), contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(ledger.main(), 1)
                    result = json.loads(out.getvalue())
                    self.assertFalse(result['bounded_passed'])
                    self.assertEqual(result['pin_status'][('pre', 'post')[phase]], bad)
                    self.assertNotIn('records', result)
        with patch.object(ledger, 'pin_status', side_effect=[(valid,ok),(valid,{'binary':'drift','source':'drift'})]), patch.object(ledger, 'survey', side_effect=ValueError('survey error')), patch.object(sys, 'argv', ['ledger']), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(ledger.main(), 1)
            self.assertEqual(json.loads(out.getvalue())['errors'], ['survey error', 'post-pin failure'])

    def test_independent_pin_reads(self):
        with patch.object(ledger.Path, 'read_bytes', side_effect=[FileNotFoundError('missing'), self.source + b'x']):
            data, statuses = ledger.pin_status()
        self.assertIsNone(data[0])
        self.assertTrue(statuses['binary'].startswith('unreadable:'))
        self.assertEqual(statuses['source'], 'drift')
        with patch.object(ledger.Path, 'read_bytes', side_effect=[self.binary + b'x', FileNotFoundError('missing')]):
            _, statuses = ledger.pin_status()
        self.assertEqual(statuses['binary'], 'drift')
        self.assertTrue(statuses['source'].startswith('unreadable:'))


if __name__ == '__main__':
    unittest.main()
