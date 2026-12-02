import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import survey as s

FIELDS = ('pc','raw','length','op','rd','rs1','rs2','imm','target','stack')
EXPECTED = [
 (0x14686,0x02d14783,4,'lbu',15,2,None,45,None,'load byte unsigned'),
 (0x1468a,0x02c14703,4,'lbu',14,2,None,44,None,'load byte unsigned'),
 (0x1468e,0x07a2,2,'c.slli',15,15,None,8,None,None),
 (0x14690,0x8fd9,2,'c.or',15,15,14,None,None,None),
 (0x14692,0x3ff7f793,4,'andi',15,15,None,1023,None,None),
 (0x14696,0x4716,2,'c.lwsp',14,2,None,68,None,'load word'),
 (0x14698,0xfffc06b7,4,'lui',13,None,None,-262144,None,None),
 (0x1469c,0x0ff68693,4,'addi',13,13,None,255,None,None),
 (0x146a0,0x8f75,2,'c.and',14,14,13,None,None,None),
 (0x146a2,0x07a2,2,'c.slli',15,15,None,8,None,None),
 (0x146a4,0x8fd9,2,'c.or',15,15,14,None,None,None),
 (0x146a6,0xc2be,2,'c.swsp',None,2,15,68,None,'store word'),
 (0x146a8,0xe43f80ef,4,'jal',1,None,None,-29118,0xd4ea,None),
]

class TestSurvey(unittest.TestCase):
    def test_actual(self):
        r = s.survey(s.BIN.read_bytes())
        self.assertTrue(r['bounded_passed'])
        self.assertEqual([tuple(i[k] for k in FIELDS) for i in r['instructions']], EXPECTED)
        p = r['prior_branch']
        self.assertEqual(tuple(p[k] for k in FIELDS), (0x14682,0x00e69a63,4,'bne',None,13,14,20,0x14696,None))

    def test_operand_and_branch_bits(self):
        data = s.BIN.read_bytes()
        for pc, bit, field in [(0x14686,7,'rd'), (0x14686,20,'imm'), (0x14690,2,'rs2'), (0x14682,15,'rs1'), (0x14682,20,'rs2'), (0x14682,8,'target'), (0x146a8,21,'target')]:
            b = bytearray(data); off = pc-s.BASE; b[off+bit//8] ^= 1 << (bit%8)
            self.assertNotEqual(s.decode(data,pc)[field], s.decode(b,pc)[field])
        b = bytearray(data); b[0x14682-s.BASE+1] ^= 1
        with self.assertRaises(ValueError): s.survey(b)

    def test_unsupported(self):
        for raw in (b'\x1f\x00\x00\x00', b'\x03\x00', b'\x00\x00'):
            _, bounded, _ = s.walk(raw, 0, 0)
            self.assertFalse(bounded)
        self.assertFalse(s.walk(s.BIN.read_bytes(), limit=1)[1])

    def test_hash_failures(self):
        for name in ('BIN_PIN', 'SOURCE_PIN'):
            out = io.StringIO()
            with patch.object(s, name, '0'*64), contextlib.redirect_stdout(out):
                self.assertEqual(s.main(), 1)
            r = json.loads(out.getvalue())
            self.assertFalse(r['bounded_passed']); self.assertFalse(r['passed'])

    def test_cli_normal_and_optimized(self):
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, *flags, str(s.Path(s.__file__))], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            r = json.loads(p.stdout)
            self.assertTrue(r['bounded_passed']); self.assertFalse(r['passed'])
            self.assertEqual(r['sha256_before'], r['sha256_after'])
            self.assertEqual(r['source_sha256_before'], r['source_sha256_after'])

if __name__ == '__main__':
    unittest.main()
