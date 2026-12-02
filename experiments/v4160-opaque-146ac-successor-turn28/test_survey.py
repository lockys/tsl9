import contextlib
import io
import json
import unittest
from unittest.mock import patch
import survey as s

# Independently transcribed from the little-endian instruction listing. Immediate
# values follow the RV32 I/U/J and compressed CI/CL-stack/CS-stack bit mappings;
# J targets are PC plus the sign-extended J immediate.
FIELDS = ('pc', 'raw', 'length', 'op', 'rd', 'rs1', 'rs2', 'imm', 'target', 'memory')
RECORDS = [
    (0x146a8, 0xe43f80ef, 4, 'jal', 1, None, None, -29118, 0xd4ea, None),
    (0x146ac, 0x3ff57513, 4, 'andi', 10, 10, None, 1023, None, None),
    (0x146b0, 0x01251793, 4, 'slli', 15, 10, None, 18, None, None),
    (0x146b4, 0x4516, 2, 'c.lwsp', 10, 2, None, 68, None, 'stack read'),
    (0x146b6, 0xf0040737, 4, 'lui', 14, None, None, 0xf0040000, None, None),
    (0x146ba, 0x177d, 2, 'c.addi', 14, 14, None, -1, None, None),
    (0x146bc, 0x8d79, 2, 'c.and', 10, 10, 14, None, None, None),
    (0x146be, 0x8d5d, 2, 'c.or', 10, 10, 15, None, None, None),
    (0x146c0, 0xc2aa, 2, 'c.swsp', None, 2, 10, 68, None, 'stack write'),
    (0x146c2, 0xdb1f80ef, 4, 'jal', 1, None, None, -29264, 0xd472, None),
]
BY_PC = {r[0]: dict(zip(FIELDS, r)) for r in RECORDS}

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.BIN.read_bytes()
        if s.digest(cls.data) != s.PIN:
            raise ValueError('actual BIN pin mismatch')

    def test_actual_window(self):
        result = s.survey(self.data)
        self.assertEqual(result['conditional_return_pc'], 0x146ac)
        self.assertEqual(result['instructions'][-1]['target'], 0xd472)
        self.assertEqual(result['stop'], 'control transfer')
        self.assertEqual(len(result['instructions']), len(RECORDS) - 1)
        self.assertEqual(result['call'], BY_PC[0x146a8])
        for expected in RECORDS:
            pc, raw, length = expected[:3]
            with self.subTest(pc=hex(pc)):
                self.assertEqual(self.data[pc-s.BASE:pc-s.BASE+length], raw.to_bytes(length, 'little'))
                self.assertEqual(s.decode(self.data, pc), dict(zip(FIELDS, expected)))
        self.assertEqual(result['instructions'], [dict(zip(FIELDS, r)) for r in RECORDS[1:]])

    def test_actual_field_mutations(self):
        # Encoded bit -> architectural field: J[21] -> imm[1],
        # I[20] -> imm[0], U[12] -> imm[12], lwsp[4] -> imm[2],
        # addi[2] -> imm[0], swsp[9] -> imm[2]. Compressed
        # read/write operands share the encoded destination register.
        cases = [(0x146a8,7,dict(rd=0)), (0x146a8,21,dict(imm=-29120,target=0xd4e8)),
                 (0x146ac,7,dict(rd=11)), (0x146ac,15,dict(rs1=11)), (0x146ac,20,dict(imm=1022)),
                 (0x146b0,7,dict(rd=14)), (0x146b0,15,dict(rs1=11)), (0x146b0,20,dict(imm=19)),
                 (0x146b4,7,dict(rd=11)), (0x146b4,4,dict(imm=64)),
                 (0x146b6,7,dict(rd=15)), (0x146b6,12,dict(imm=0xf0041000)),
                 (0x146ba,7,dict(rd=15,rs1=15)), (0x146ba,2,dict(imm=-2)),
                 (0x146bc,7,dict(rd=11,rs1=11)), (0x146bc,2,dict(rs2=15)),
                 (0x146be,7,dict(rd=11,rs1=11)), (0x146be,2,dict(rs2=14)),
                 (0x146c0,2,dict(rs2=11)), (0x146c0,9,dict(imm=64)),
                 (0x146c2,7,dict(rd=0)), (0x146c2,21,dict(imm=-29262,target=0xd474))]
        for pc, bit, changes in cases:
            with self.subTest(pc=hex(pc), bit=bit):
                d = bytearray(self.data)
                d[pc-s.BASE+bit//8] ^= 1 << (bit % 8)
                expected = dict(BY_PC[pc], **changes)
                expected['raw'] ^= 1 << bit
                self.assertEqual(s.decode(d,pc), expected)
                with self.assertRaises(ValueError): s.survey(d)
        for pc, bit in [(0x146a8,2),(0x146ac,12),(0x146b0,12),(0x146b4,13),
                        (0x146b6,2),(0x146ba,13),(0x146bc,5),(0x146be,5),
                        (0x146c0,13),(0x146c2,2)]:
            with self.subTest(pc=hex(pc), bit=bit):
                d = bytearray(self.data)
                d[pc-s.BASE+bit//8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError): s.survey(d)

    def test_unsupported_and_truncation(self):
        for data, pc in [(b'',0), (b'\x03\x00',0), (b'\x1f\x00\x00\x00',0),
                         (b'\x00\x00',0), (b'\x02\x40',0), (b'\x01\x00',1)]:
            with self.assertRaises(s.Unsupported): s.decode(data, pc, 0)
        self.assertTrue(s.walk(b'\x00\x00',0,0)[1].startswith('unsupported'))
        self.assertTrue(s.walk(self.data,limit=0)[1].startswith('unsupported'))
        for end in (0x146ad, 0x146ae, 0x146c4):
            with self.assertRaises(ValueError): s.survey(self.data[:end-s.BASE])

    def test_main_snapshots_and_no_leak(self):
        class Input:
            def read_bytes(inner): return self.data
        def run(snapshots, analysis=None):
            out, err = io.StringIO(), io.StringIO()
            with patch.object(s,'BIN',Input()), patch.object(s,'snapshot',side_effect=snapshots) as mock, \
                 contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                if analysis:
                    with patch.object(s,'survey',side_effect=analysis): self.assertEqual(s.main(),1)
                else: self.assertEqual(s.main(),1)
                self.assertEqual(mock.call_count,2)
            return out.getvalue(), err.getvalue()
        out, err = run([s.PIN,s.PIN])
        self.assertEqual(err,'')
        self.assertTrue(json.loads(out)['bounded_passed'])
        self.assertFalse(json.loads(out)['passed'])
        for values in ([OSError('secret'),s.PIN], ['changed',s.PIN],
                       [s.PIN,OSError('secret')], [s.PIN,'changed']):
            self.assertEqual(run(values), ('','input or analysis failed\n'))
        self.assertEqual(run([s.PIN,s.PIN],ValueError('secret')), ('','input or analysis failed\n'))
        with patch.object(s,'BIN',type('Changed',(),{'read_bytes':lambda self:b'changed'})()), \
             patch.object(s,'snapshot',side_effect=[s.PIN,s.PIN]), \
             contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(s.main(),1)
            self.assertEqual(out.getvalue(),'')

if __name__ == '__main__': unittest.main()
