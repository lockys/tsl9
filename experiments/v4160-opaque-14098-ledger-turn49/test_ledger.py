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
        cls.data, _ = ledger.snapshot()

    def test_actual(self):
        self.assertEqual(ledger.validate(*[self.data[k] for k in ('binary', 'reference', 'target')]), ledger.EXPECTED)

    def test_reference_bits(self):
        # Immediate bit positions in the instruction, in immediate significance order.
        mapping = {3: 1, 4: 2, 5: 3, 11: 4, 2: 5, 7: 6, 6: 7, 9: 8, 10: 9, 8: 10, 12: 11}
        for bit in range(16):
            with self.subTest(bit=bit):
                h = 0xbab1 ^ (1 << bit)
                if bit in mapping:
                    value = ((-1700 & 4095) ^ (1 << mapping[bit]))
                    expected = value - 4096 if value >= 2048 else value
                    self.assertEqual(ledger.cj(h), expected)
                else:
                    with self.assertRaises(ValueError): ledger.cj(h)
                b = bytearray(self.data['binary']); b[0x1473c-ledger.BASE:0x1473e-ledger.BASE] = h.to_bytes(2, 'little')
                with self.assertRaises(ValueError): ledger.validate(b, self.data['reference'], self.data['target'])

    def test_target_bits(self):
        # Every changed bit must change the exact row or produce an invalid opcode.
        for row in ledger.EXPECTED:
            pc, raw = row[:2]
            h = int.from_bytes(bytes.fromhex(raw), 'little')
            for bit in range(16):
                with self.subTest(pc=hex(pc), bit=bit):
                    changed = h ^ (1 << bit)
                    try:
                        decoded = ledger.decode(changed, pc)
                    except ValueError:
                        decoded = None
                    self.assertNotEqual(decoded, row)
                    b = bytearray(self.data['binary']); b[pc-ledger.BASE:pc-ledger.BASE+2] = changed.to_bytes(2, 'little')
                    with self.assertRaises(ValueError): ledger.validate(b, self.data['reference'], self.data['target'])

    def test_all_operand_bits_exact(self):
        # Independent field mapping; XORing an immediate toggles that value bit.
        offsets = {2: 6, 3: 7, 4: 2, 5: 3, 6: 4, 12: 5}
        for row in ledger.EXPECTED[:5]:
            pc, raw, op, rd, rs1, rs2, imm = row
            h = int.from_bytes(bytes.fromhex(raw), 'little')
            for bit, dest in list(offsets.items()) + [(b, b - 7) for b in range(7, 12)]:
                v = h ^ (1 << bit)
                new_rd = rd ^ (1 << dest) if bit in range(7, 12) else rd
                if new_rd == 0:
                    with self.assertRaises(ValueError): ledger.decode(v, pc)
                else:
                    new_imm = imm ^ (1 << dest) if bit in offsets else imm
                    self.assertEqual(ledger.decode(v, pc), (pc, v.to_bytes(2, 'little').hex(), op, new_rd, rs1, rs2, new_imm))
        for bit, dest in {2: 5, 3: 7, 4: 8, 5: 6, 6: 4, 12: 9}.items():
            v = 0x6129 ^ (1 << bit)
            imm = 192 ^ (1 << dest)
            if imm & 512: imm -= 1024
            if imm == 0:
                with self.assertRaises(ValueError): ledger.decode(v, 0x140a2)
            else:
                self.assertEqual(ledger.decode(v, 0x140a2), (0x140a2, v.to_bytes(2, 'little').hex(), 'c.addi16sp', 2, 2, None, imm))
        for bit in range(7, 12):
            v = 0x8082 ^ (1 << bit)
            rs = 1 ^ (1 << (bit - 7))
            if rs == 0:
                with self.assertRaises(ValueError): ledger.decode(v, 0x140a4)
            else:
                self.assertEqual(ledger.decode(v, 0x140a4), (0x140a4, v.to_bytes(2, 'little').hex(), 'c.jr', 0, rs, None, 0))

    def test_semantic_bits(self):
        row = ledger.decode(0x50fa ^ (1 << 4), 0x14098)
        self.assertEqual(row, (0x14098, 'ea50', 'c.lwsp', 1, 2, None, 184))
        self.assertEqual(ledger.decode(0x6129 ^ (1 << 6), 0x140a2)[-1], 208)
        self.assertEqual(ledger.decode(0x8082 ^ (1 << 8), 0x140a4)[4], 3)
        for h in (0x50f8, 0x6128, 0x8080, 0x8002):
            with self.assertRaises(ValueError): ledger.decode(h, 0)

    def test_source_and_cli(self):
        with self.assertRaises(ValueError):
            ledger.validate(self.data['binary'], self.data['reference'], self.data['target'].replace(b'188(sp)', b'184(sp)'))
        actual = ledger.snapshot()
        bad = (actual[0], {k: dict(v, matches=False) for k, v in actual[1].items()})
        for args, pre, post in [([], False, False), (['--bad'], False, False), ([], True, False), ([], False, True)]:
            with self.subTest(args=args, pre=pre, post=post), mock.patch.object(sys, 'argv', ['ledger.py'] + args), mock.patch.object(ledger, 'snapshot', side_effect=[bad if pre else actual, bad if post else actual]), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ledger.main(), 1)
                result = json.loads(out.getvalue())
                self.assertFalse(result['passed'])
                self.assertEqual(result['bounded_passed'], not (args or pre or post))
                self.assertEqual(set(result['hashes']['before']), set(ledger.PATHS))
                self.assertEqual(set(result['hashes']['after']), set(ledger.PATHS))


if __name__ == '__main__':
    unittest.main()
