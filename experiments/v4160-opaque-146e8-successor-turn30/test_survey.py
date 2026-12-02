import contextlib
import io
import json
import unittest
from unittest.mock import patch
import survey as s

F = ('pc', 'raw', 'bytes', 'length', 'op', 'rd', 'rs1', 'rs2', 'imm', 'target')
# Independently transcribed encodings and operands, not decoder input.
ROWS = [
 (0x146e4,0xc3ff80ef,'ef80ffc3',4,'jal',1,None,None,-29634,0xd322),
 (0x146e8,0x890d,'0d89',2,'c.andi',10,10,None,3,None),
 (0x146ea,0x01c51793,'9317c501',4,'slli',15,10,None,28,None),
 (0x146ee,0x4516,'1645',2,'c.lwsp',10,2,None,68,None),
 (0x146f0,0xd0000737,'370700d0',4,'lui',14,None,None,0xd0000000,None),
 (0x146f4,0x177d,'7d17',2,'c.addi',14,14,None,-1,None),
 (0x146f6,0x8d79,'798d',2,'c.and',10,10,14,None,None),
 (0x146f8,0x8d5d,'5d8d',2,'c.or',10,10,15,None,None),
 (0x146fa,0xc2aa,'aac2',2,'c.swsp',None,2,10,68,None),
 (0x146fc,0xde5f80ef,'ef805fde',4,'jal',1,None,None,-29212,0xd4e0)]
BY = {row[0]: dict(zip(F,row)) for row in ROWS}

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.BIN.read_bytes()
        if (s.sha(cls.data), s.sha(s.SOURCE.read_bytes())) != s.PINS: raise ValueError('pin')

    def test_listing(self):
        result = s.survey(self.data)
        self.assertEqual(result['call'], BY[0x146e4])
        self.assertEqual(result['conditional_return_pc'], 0x146e8)
        self.assertEqual(result['instructions'], [dict(zip(F,r)) for r in ROWS[1:]])
        self.assertEqual(result['stop'], dict(reason='control transfer',pc=0x146fc))
        for row in ROWS:
            self.assertEqual(s.decode(self.data,row[0]),dict(zip(F,row)))

    def test_operand_bits(self):
        cases = [
          (0x146e4,7,dict(rd=0)),(0x146e4,21,dict(imm=-29636,target=0xd320)),
          (0x146e8,7,dict(rd=11,rs1=11)),(0x146e8,2,dict(imm=2)),
          (0x146ea,7,dict(rd=14)),(0x146ea,15,dict(rs1=11)),(0x146ea,20,dict(imm=29)),
          (0x146ee,7,dict(rd=11)),(0x146ee,4,dict(imm=64)),
          (0x146f0,7,dict(rd=15)),(0x146f0,12,dict(imm=0xd0001000)),
          (0x146f4,7,dict(rd=15,rs1=15)),(0x146f4,2,dict(imm=-2)),
          (0x146f6,7,dict(rd=11,rs1=11)),(0x146f6,2,dict(rs2=15)),
          (0x146f8,7,dict(rd=11,rs1=11)),(0x146f8,2,dict(rs2=14)),
          (0x146fa,2,dict(rs2=11)),(0x146fa,9,dict(imm=64)),
          (0x146fc,7,dict(rd=0)),(0x146fc,21,dict(imm=-29210,target=0xd4e2))]
        for pc,bit,changes in cases:
            with self.subTest(pc=hex(pc),bit=bit):
                data = bytearray(self.data)
                data[pc-s.BASE+bit//8] ^= 1 << (bit%8)
                expected = dict(BY[pc],**changes)
                expected['raw'] ^= 1 << bit
                expected['bytes'] = expected['raw'].to_bytes(expected['length'],'little').hex()
                self.assertEqual(s.decode(data,pc),expected)

    def test_fail_closed_decoder(self):
        for data,pc in [(b'',0),(b'\x03\x00',0),(b'\x1f\x00\x00\x00',0),(b'\x00\x00',0),(b'\x01\x00',1)]:
            with self.assertRaises(s.Unsupported): s.decode(data,pc,0)
        self.assertEqual(s.walk(b'\x00\x00',0,0)[1]['reason'],'unsupported')
        self.assertEqual(s.walk(self.data,limit=0)[1]['reason'],'unsupported')

    def test_main_fail_closed(self):
        def run(side_effect=None, walk=None):
            out,err = io.StringIO(),io.StringIO()
            with patch.object(s,'sha',side_effect=side_effect or s.sha), patch.object(s,'walk',side_effect=walk or s.walk), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(s.main(),1)
            return out.getvalue(),err.getvalue()
        b,a = s.PINS
        out,err = run()
        self.assertEqual(err,'')
        self.assertTrue(json.loads(out)['bounded_passed'])
        self.assertFalse(json.loads(out)['passed'])
        for pins in ([b,a,b,'bad',a],[b,a,b,b,'bad'],['bad',a,b,a],[b,a,'bad',b,a],[b,a,b,OSError('secret')]):
            self.assertEqual(run(pins),('','input or analysis failed\n'))
        for walked in [([],dict(reason='unsupported',pc=0x146e8)), ([],dict(reason='control transfer',pc=0x146fc)), ([dict(BY[0x146fc],target=0)],dict(reason='control transfer',pc=0x146fc))]:
            self.assertEqual(run(walk=lambda data: walked),('','input or analysis failed\n'))

if __name__ == '__main__': unittest.main()
