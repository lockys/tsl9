import contextlib
import io
import json
import sys
import unittest
from unittest import mock
import ledger


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = ledger.BIN.read_bytes()
        cls.source = ledger.SOURCE.read_bytes()

    def test_actual(self):
        self.assertEqual(ledger.survey(self.binary, self.source)['records'], ledger.EXPECTED)

    def test_all_instruction_bits(self):
        branch = {7: 11, 8: 1, 9: 2, 10: 3, 11: 4, 25: 5, 26: 6, 27: 7, 28: 8, 29: 9, 30: 10, 31: 12}
        lw = {2: 6, 3: 7, 4: 2, 5: 3, 6: 4, 12: 5}
        add = {2: 5, 3: 7, 4: 8, 5: 6, 6: 4, 12: 9}
        for expected in ledger.EXPECTED:
            size, pc, op = expected['size'], expected['pc'], expected['op']
            raw = int.from_bytes(bytes.fromhex(expected['raw']), 'little')
            for bit in range(size * 8):
                with self.subTest(pc=hex(pc), bit=bit):
                    data = (raw ^ (1 << bit)).to_bytes(size, 'little')
                    b = bytearray(self.binary)
                    b[pc-ledger.BASE:pc-ledger.BASE+size] = data
                    with self.assertRaises(ValueError):
                        ledger.survey(b, self.source)
                    want = dict(expected, raw=data.hex())
                    if op == 'bne':
                        if bit < 7 or 12 <= bit <= 14:
                            with self.assertRaises(ValueError): ledger.decode(data, pc)
                            continue
                        if 15 <= bit <= 19: want['rs1'] ^= 1 << (bit-15)
                        elif 20 <= bit <= 24: want['rs2'] ^= 1 << (bit-20)
                        else:
                            imm = (expected['offset'] & 8191) ^ (1 << branch[bit])
                            want['offset'] = imm - 8192 if imm & 4096 else imm
                            want['target'] = (pc + want['offset']) & 0xffffffff
                    elif op == 'c.lwsp' and bit in lw:
                        want['offset'] ^= 1 << lw[bit]
                    elif op == 'c.lwsp' and 7 <= bit <= 11:
                        want['rd'] ^= 1 << (bit-7)
                        if not want['rd']:
                            with self.assertRaises(ValueError): ledger.decode(data, pc)
                            continue
                    elif op == 'c.addi16sp' and bit in add:
                        imm = (expected['offset'] & 1023) ^ (1 << add[bit])
                        if not imm:
                            with self.assertRaises(ValueError): ledger.decode(data, pc)
                            continue
                        want['offset'] = imm - 1024 if imm & 512 else imm
                    elif op == 'c.jr' and 7 <= bit <= 11:
                        want['rs1'] ^= 1 << (bit-7)
                        if not want['rs1']:
                            with self.assertRaises(ValueError): ledger.decode(data, pc)
                            continue
                    else:
                        # Encoding or fixed sub-opcode bit; outside the supported subset.
                        with self.assertRaises(ValueError): ledger.decode(data, pc)
                        continue
                    self.assertEqual(ledger.decode(data, pc), want)

    def test_rejection(self):
        for part in ledger.SOURCE_PARTS:
            with self.assertRaises(ValueError): ledger.survey(self.binary, self.source.replace(part.encode(), b'changed'))
            with self.assertRaises(ValueError): ledger.survey(self.binary, self.source + part.encode())
        with self.assertRaises(ValueError): ledger.survey(self.binary[:0x8aca-ledger.BASE], self.source)
        for data in (b'', b'\x03', b'\x03\x00', b'\x03\x00\x00', b'\x01\x00', b'\x02\x40'):
            with self.assertRaises(ValueError): ledger.decode(data, 0)
        with self.assertRaises(ValueError): ledger.decode(b'\x82\x80', 1)

    def run_main(self, args):
        with mock.patch.object(sys, 'argv', ['ledger.py'] + args), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(ledger.main(), 1)
            result = json.loads(out.getvalue())
            self.assertFalse(result['passed'])
            self.assertEqual(set(result['hashes']), {'before', 'after'})
            return result

    def test_cli_and_pins(self):
        self.assertTrue(self.run_main([])['bounded_passed'])
        self.assertFalse(self.run_main(['bad'])['bounded_passed'])
        actual = ledger.pins()
        for name in ('binary', 'source'):
            for phase in (0, 1):
                status = {k: dict(v) for k, v in actual[1].items()}
                status[name]['matches'] = False
                calls = [actual, actual]
                calls[phase] = (actual[0], status)
                with self.subTest(name=name, phase=phase), mock.patch.object(ledger, 'pins', side_effect=calls):
                    self.assertFalse(self.run_main([])['bounded_passed'])
        for name in ('binary', 'source'):
            with self.subTest(missing=name), mock.patch.object(ledger, 'BIN' if name == 'binary' else 'SOURCE', ledger.ROOT / 'missing-file'):
                self.assertFalse(self.run_main([])['bounded_passed'])
        with mock.patch.object(ledger, 'survey', side_effect=ValueError('decode failure')):
            self.assertFalse(self.run_main([])['bounded_passed'])


if __name__ == '__main__': unittest.main()
