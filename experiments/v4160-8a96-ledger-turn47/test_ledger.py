import contextlib
import io
import json
import sys
import unittest
from unittest import mock

import ledger


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = ledger.BIN.read_bytes()
        cls.source = ledger.SOURCE.read_bytes()

    def test_records(self):
        self.assertEqual(ledger.survey(self.binary, self.source)['records'], ledger.EXPECTED)

    def test_actual_every_bit(self):
        # Independent instruction-bit to semantic-field map for each real word.
        branch_bits = {7: 11, 8: 1, 9: 2, 10: 3, 11: 4, 25: 5, 26: 6,
                       27: 7, 28: 8, 29: 9, 30: 10, 31: 12}
        for expected in ledger.EXPECTED:
            raw = int.from_bytes(bytes.fromhex(expected['raw']), 'little')
            for bit in range(32):
                with self.subTest(pc=expected['pc'], bit=bit):
                    changed = raw ^ (1 << bit)
                    data = changed.to_bytes(4, 'little')
                    b = bytearray(self.binary)
                    pos = expected['pc'] - ledger.BASE
                    b[pos:pos+4] = data
                    with self.assertRaises(ValueError):
                        ledger.survey(b, self.source)
                    # opcode/funct3 flips are not in this decoder's supported subset.
                    if bit < 7 or 12 <= bit <= 14:
                        with self.assertRaises(ValueError):
                            ledger.decode(data, expected['pc'])
                        continue
                    want = dict(expected, raw=data.hex())
                    if expected['op'] == 'lhu':
                        if bit < 12:
                            want['rd'] ^= 1 << (bit - 7)
                        elif bit < 20:
                            want['rs1'] ^= 1 << (bit - 15)
                        else:
                            imm = (expected['offset'] & 4095) ^ (1 << (bit - 20))
                            want['offset'] = imm - 4096 if imm & 2048 else imm
                    else:
                        if 15 <= bit <= 19:
                            want['rs1'] ^= 1 << (bit - 15)
                        elif 20 <= bit <= 24:
                            want['rs2'] ^= 1 << (bit - 20)
                        else:
                            imm = (expected['offset'] & 8191) ^ (1 << branch_bits[bit])
                            want['offset'] = imm - 8192 if imm & 4096 else imm
                            want['target'] = (expected['pc'] + want['offset']) & 0xffffffff
                    self.assertEqual(ledger.decode(data, expected['pc']), want)

    def test_boundaries(self):
        # BNE x0,x0 with minimum and maximum signed B immediates.
        for raw, offset, target in [('63100080', -4096, 0xfffff000),
                                    ('e31f007e', 4094, 4094),
                                    ('63100000', 0, 0)]:
            r = ledger.decode(bytes.fromhex(raw), 0)
            self.assertEqual((r['offset'], r['target']), (offset, target))
        self.assertEqual(ledger.decode(bytes.fromhex('83d7f1ff'), 0)['offset'], -1)
        self.assertEqual(ledger.decode(bytes.fromhex('83d7f17f'), 0)['offset'], 2047)
        for data in (b'', b'\x03', b'\x03\x50', b'\x03\x50\x00', b'\x01\x00', b'\x13\x00\x00\x00'):
            with self.assertRaises(ValueError):
                ledger.decode(data, 0)
        with self.assertRaises(ValueError):
            ledger.decode(bytes.fromhex('63100000'), 1)
        self.assertEqual(ledger.decode(bytes.fromhex('e31f007e'), 0xfffff000)['target'], 0xfffffffe)

    def test_source(self):
        for part in ledger.SOURCE_PARTS:
            self.assertEqual(self.source.count(part.encode()), 1)
            with self.assertRaises(ValueError):
                ledger.survey(self.binary, self.source.replace(part.encode(), b'changed'))
        with self.assertRaises(ValueError):
            ledger.survey(self.binary, self.source + ledger.SOURCE_PARTS[1].encode())

    def test_cli(self):
        actual = ledger.pins()
        for name in ('binary', 'source'):
            for phase in (0, 1):
                bad_status = {k: dict(v) for k, v in actual[1].items()}
                bad_status[name]['matches'] = False
                calls = [actual, actual]
                calls[phase] = (actual[0], bad_status)
                with self.subTest(name=name, phase=phase), mock.patch.object(ledger, 'pins', side_effect=calls), mock.patch.object(sys, 'argv', ['ledger.py']), contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(ledger.main(), 1)
                    result = json.loads(out.getvalue())
                    self.assertFalse(result['passed'])
                    self.assertFalse(result['bounded_passed'])
                    self.assertEqual(set(result['hashes']), {'before', 'after'})
        for args, bounded in [([], True), (['--bad'], False)]:
            with mock.patch.object(sys, 'argv', ['ledger.py'] + args), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ledger.main(), 1)
                result = json.loads(out.getvalue())
                self.assertFalse(result['passed'])
                self.assertEqual(result['bounded_passed'], bounded)


if __name__ == '__main__':
    unittest.main()
