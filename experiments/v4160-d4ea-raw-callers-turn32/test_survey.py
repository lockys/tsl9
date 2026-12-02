import contextlib
import io
import json
import unittest
from unittest.mock import patch
import survey as s


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.BIN.read_bytes()
        if s.digest(cls.data) != s.PIN:
            raise ValueError('reference pin')

    def test_manual_positive(self):
        row = s.decode(self.data, 0x146a8 - s.BASE)
        self.assertEqual(row, dict(pc=0x146a8, opcode_bytes='ef803fe4', op='jal', rd=1,
                                   immediate=-29118, target=0xd4ea,
                                   caller_site_in_opaque_region=True))
        self.assertEqual(s.scan(self.data), [
            dict(pc=0x13a9a, opcode_bytes='ef901fa5', op='jal', rd=1,
                 immediate=-26032, target=0xd4ea, caller_site_in_opaque_region=False),
            row,
        ])

    def test_boundaries_and_wrap(self):
        # Independently specified bit patterns for the signed extremes.
        for raw, op, imm in [(0x8000006f, 'jal', -1048576), (0x7ffff06f, 'jal', 1048574),
                             (0x3001, 'c.jal', -2048), (0x2ffd, 'c.jal', 2046),
                             (0xb001, 'c.j', -2048), (0xaffd, 'c.j', 2046)]:
            size = 4 if op == 'jal' else 2
            for pc in (0, 0xfffffffe):
                row = s.decode(raw.to_bytes(size, 'little'), 0, pc)
                self.assertEqual((row['op'], row['immediate'], row['target']),
                                 (op, imm, (pc + imm) & 0xffffffff))
        self.assertIsNone(s.decode(b'\x6f\x00', 0, 0))
        self.assertIsNone(s.decode(b'\x01\xa0', 1, 0))
        self.assertEqual(len(s.scan(b'\x01\xa0\x01\xa0', 0, 0)), 1)
        self.assertFalse(s.decode(b'\x01\xa0', 0, s.OPAQUE_HI)['caller_site_in_opaque_region'])

    def test_compressed_jump_each_immediate_and_opcode_bit(self):
        # Instruction bit -> signed immediate contribution, from the ISA encoding.
        mapping = {12: -2048, 11: 16, 10: 512, 9: 256, 8: 1024,
                   7: 64, 6: 128, 5: 8, 4: 4, 3: 2, 2: 32}
        pc = 0x1000
        for raw, op, rd, other, other_rd in [(0xa001, 'c.j', 0, 'c.jal', 1),
                                             (0x2001, 'c.jal', 1, 'c.j', 0)]:
            for bit, imm in mapping.items():
                with self.subTest(op=op, immediate_bit=bit):
                    encoded = (raw | (1 << bit)).to_bytes(2, 'little')
                    self.assertEqual(s.decode(encoded, 0, pc),
                                     dict(pc=pc, opcode_bytes=encoded.hex(), op=op, rd=rd,
                                          immediate=imm, target=pc + imm,
                                          caller_site_in_opaque_region=False))
            for bit in (0, 1, 13, 14, 15):
                with self.subTest(op=op, opcode_bit=bit):
                    encoded = (raw ^ (1 << bit)).to_bytes(2, 'little')
                    expected = (dict(pc=pc, opcode_bytes=encoded.hex(), op=other, rd=other_rd,
                                     immediate=0, target=pc, caller_site_in_opaque_region=False)
                                if bit == 15 else None)
                    self.assertEqual(s.decode(encoded, 0, pc), expected)

    def test_actual_mutation_every_immediate_and_opcode_bit(self):
        off = 0x146a8 - s.BASE
        original = s.decode(self.data, off)
        for bit in range(12, 32):
            data = bytearray(self.data)
            data[off + bit // 8] ^= 1 << (bit % 8)
            row = s.decode(data, off)
            self.assertEqual(row['op'], 'jal')
            self.assertNotEqual(row['target'], original['target'])
            self.assertNotIn(0x146a8, [r['pc'] for r in s.scan(data)])
        for bit in range(7):
            data = bytearray(self.data)
            data[off + bit // 8] ^= 1 << (bit % 8)
            row = s.decode(data, off)
            self.assertTrue(row is None or row['op'] != 'jal')
            self.assertNotIn(0x146a8, [r['pc'] for r in s.scan(data)])

    def test_fail_closed(self):
        class Input:
            def read_bytes(inner):
                return self.data
        def run(snapshots, analysis=None, input_file=None):
            out, err = io.StringIO(), io.StringIO()
            with patch.object(s, 'BIN', input_file or Input()), patch.object(s, 'snapshot', side_effect=snapshots) as snaps, \
                 patch.object(s, 'scan', side_effect=analysis or s.scan), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(s.main(), 1)
                self.assertEqual(snaps.call_count, 2)
            return out.getvalue(), err.getvalue()
        out, err = run([s.PIN, s.PIN])
        self.assertEqual(err, '')
        self.assertFalse(json.loads(out)['passed'])
        for snapshots in ([OSError('secret'), s.PIN], ['bad', s.PIN],
                          [s.PIN, OSError('secret')], [s.PIN, 'bad']):
            self.assertEqual(run(snapshots), ('', 'input or analysis failed\n'))
        self.assertEqual(run([s.PIN, s.PIN], ValueError('secret')), ('', 'input or analysis failed\n'))
        self.assertEqual(run([s.PIN, s.PIN], RuntimeError('secret')), ('', 'input or analysis failed\n'))
        class Bad:
            def read_bytes(inner):
                raise OSError('secret')
        self.assertEqual(run([s.PIN, s.PIN], input_file=Bad()), ('', 'input or analysis failed\n'))


if __name__ == '__main__':
    unittest.main()
