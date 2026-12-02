import contextlib
import io
import json
import unittest
from unittest.mock import patch
import survey as s

# Independently transcribed local listing; not used by the decoder as an oracle.
F = ('pc','raw','length','op','rd','rs1','rs2','imm','target','memory')
R = [
 (0x146c2,0xdb1f80ef,4,'jal',1,None,None,-29264,0xd472,None),
 (0x146c6,0x4796,2,'c.lwsp',15,2,None,68,None,'stack read word'),
 (0x146c8,0x01e51713,4,'slli',14,10,None,30,None,None),
 (0x146cc,0x8109,2,'c.srli',10,10,None,2,None,None),
 (0x146ce,0x078a,2,'c.slli',15,15,None,2,None,None),
 (0x146d0,0x8389,2,'c.srli',15,15,None,2,None,None),
 (0x146d2,0x8fd9,2,'c.or',15,15,14,None,None,None),
 (0x146d4,0xc2be,2,'c.swsp',None,2,15,68,None,'stack write word'),
 (0x146d6,0x47a6,2,'c.lwsp',15,2,None,72,None,'stack read word'),
 (0x146d8,0x07f57513,4,'andi',10,10,None,127,None,None),
 (0x146dc,0xf807f793,4,'andi',15,15,None,-128,None,None),
 (0x146e0,0x8d5d,2,'c.or',10,10,15,None,None,None),
 (0x146e2,0xc4aa,2,'c.swsp',None,2,10,72,None,'stack write word'),
 (0x146e4,0xc3ff80ef,4,'jal',1,None,None,-29634,0xd322,None)]
BY = {r[0]:dict(zip(F,r)) for r in R}

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.BIN.read_bytes()
        if s.sha(cls.data) != s.PINS[0] or s.sha(s.SOURCE.read_bytes()) != s.PINS[1]:
            raise ValueError('pin')

    def test_records(self):
        result = s.survey(self.data)
        self.assertEqual(result['call'], BY[0x146c2])
        self.assertEqual(result['conditional_return_pc'],0x146c6)
        self.assertEqual(result['instructions'],[dict(zip(F,r)) for r in R[1:]])
        self.assertEqual(result['stop'],dict(reason='control transfer',pc=0x146e4))
        for row in R:
            pc,raw,n = row[:3]
            self.assertEqual(self.data[pc-s.BASE:pc-s.BASE+n],raw.to_bytes(n,'little'))
            self.assertEqual(s.decode(self.data,pc),dict(zip(F,row)))

    def test_operand_mutations(self):
        cases = [
          (0x146c2,7,dict(rd=0)),(0x146c2,21,dict(imm=-29262,target=0xd474)),
          (0x146c6,7,dict(rd=14)),(0x146c6,4,dict(imm=64)),
          (0x146c8,7,dict(rd=15)),(0x146c8,15,dict(rs1=11)),(0x146c8,20,dict(imm=31)),
          (0x146cc,7,dict(rd=11,rs1=11)),(0x146cc,2,dict(imm=3)),
          (0x146ce,7,dict(rd=14,rs1=14)),(0x146ce,2,dict(imm=3)),
          (0x146d0,7,dict(rd=14,rs1=14)),(0x146d0,2,dict(imm=3)),
          (0x146d2,7,dict(rd=14,rs1=14)),(0x146d2,2,dict(rs2=15)),
          (0x146d4,2,dict(rs2=14)),(0x146d4,9,dict(imm=64)),
          (0x146d6,7,dict(rd=14)),(0x146d6,4,dict(imm=76)),
          (0x146d8,7,dict(rd=11)),(0x146d8,15,dict(rs1=11)),(0x146d8,20,dict(imm=126)),
          (0x146dc,7,dict(rd=14)),(0x146dc,15,dict(rs1=14)),(0x146dc,20,dict(imm=-127)),
          (0x146e0,7,dict(rd=11,rs1=11)),(0x146e0,2,dict(rs2=14)),
          (0x146e2,2,dict(rs2=11)),(0x146e2,9,dict(imm=76)),
          (0x146e4,7,dict(rd=0)),(0x146e4,21,dict(imm=-29636,target=0xd320))]
        for pc,bit,changes in cases:
            with self.subTest(pc=hex(pc),bit=bit):
                data = bytearray(self.data)
                data[pc-s.BASE+bit//8] ^= 1 << (bit%8)
                expected = dict(BY[pc],**changes)
                expected['raw'] ^= 1 << bit
                self.assertEqual(s.decode(data,pc),expected)

    def test_unsupported(self):
        for data,pc in [(b'',0),(b'\x03\x00',0),(b'\x1f\x00\x00\x00',0),(b'\x00\x00',0),(b'\x01\x00',1)]:
            with self.assertRaises(s.Unsupported): s.decode(data,pc,0)
        self.assertEqual(s.walk(b'\x00\x00',0,0)[1]['reason'],'unsupported')
        self.assertEqual(s.walk(self.data,limit=0)[1]['reason'],'unsupported')

    def test_main_rejects_incomplete_walk(self):
        instructions = [dict(zip(F, row)) for row in R[1:]]
        cases = [
            (instructions[:-1], dict(reason='unsupported', pc=0x146e4, detail='standard encoding')),
            (instructions[:-1], dict(reason='unsupported', pc=0x146e4, detail='instruction limit')),
            (instructions[:-1], dict(reason='control transfer', pc=0x146e2)),
            (instructions, dict(reason='control transfer', pc=0x146e6)),
            (instructions[:-1] + [dict(instructions[-1], target=0xd320)], dict(reason='control transfer', pc=0x146e4)),
            (instructions[:-1] + [dict(instructions[-1], raw=0xc3df80ef)], dict(reason='control transfer', pc=0x146e4)),
        ]
        for walked in cases:
            with self.subTest(walked=walked):
                out, err = io.StringIO(), io.StringIO()
                with patch.object(s, 'walk', return_value=walked), patch.object(s, 'sha', wraps=s.sha) as hashed, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    self.assertEqual(s.main(), 1)
                self.assertEqual(hashed.call_count, 5)  # pre, input, and post pins
                self.assertEqual((out.getvalue(), err.getvalue()), ('', 'input or analysis failed\n'))

    def test_main_fail_closed(self):
        class Input:
            def __init__(self, data): self.data = data
            def read_bytes(self): return self.data
        binary, source = Input(self.data), Input(s.SOURCE.read_bytes())
        def run(items):
            out,err = io.StringIO(),io.StringIO()
            with patch.object(s,'BIN',binary), patch.object(s,'SOURCE',source), patch.object(s,'sha',side_effect=items), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(s.main(),1)
            return out.getvalue(),err.getvalue()
        b,a = s.PINS
        out,err = run([b,a,b,b,a])
        self.assertEqual(err,'')
        self.assertTrue(json.loads(out)['bounded_passed'])
        self.assertFalse(json.loads(out)['passed'])
        for values in ([b,a,b,'bad',a], [b,a,b,b,'bad'], ['bad',a,b,a], [b,a,'bad',b,a], [b,a,b,OSError('secret')]):
            self.assertEqual(run(values),('','input or analysis failed\n'))

if __name__ == '__main__': unittest.main()
