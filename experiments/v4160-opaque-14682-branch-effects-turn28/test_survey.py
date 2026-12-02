import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import survey as s

class Tests(unittest.TestCase):
    def test_actual(self):
        r = s.survey(s.BIN.read_bytes())
        self.assertEqual([tuple(i[k] for k in s.FIELDS) for i in [r['branch'], *r['fallthrough']]], s.EXPECTED)
        self.assertEqual(r['join'], 0x14696)
        f = r['comparison']['fallthrough']
        self.assertEqual([(x['pc'], x['address'], x['bytes']) for x in f['segment_memory_reads']], [(0x14686, 'sp+45', 1), (0x1468a, 'sp+44', 1)])
        self.assertEqual(f['segment_memory_writes'], [])
        self.assertEqual([x['register'] for x in f['segment_register_destinations']], [15,14,15,15,15])
        self.assertEqual(r['comparison']['taken'], {'segment_memory_reads': [], 'segment_memory_writes': [], 'segment_register_destinations': []})

    def test_operand_bit_mutations(self):
        data = s.BIN.read_bytes()
        for pc, bit, field in [(0x14682,15,'rs1'), (0x14682,20,'rs2'), (0x14682,8,'target'), (0x14686,7,'rd'), (0x14686,15,'rs1'), (0x14686,20,'imm'), (0x1468a,20,'imm'), (0x1468e,2,'imm'), (0x14690,2,'rs2'), (0x14692,20,'imm')]:
            with self.subTest(pc=pc, bit=bit):
                changed = bytearray(data); off = pc - s.BASE + bit // 8; changed[off] ^= 1 << (bit % 8)
                self.assertNotEqual(s.decode(data, pc)[field], s.decode(changed, pc)[field])
                with self.assertRaises(ValueError): s.survey(changed)

    def test_bad_length_and_branch(self):
        data = s.BIN.read_bytes()
        for raw in (b'\x1f\x00\x00\x00', b'\x00\x00', b'\x03\x00'):
            with self.assertRaises(ValueError): s.decode(raw, s.BASE)
        changed = bytearray(data); changed[0x1468e-s.BASE:0x14690-s.BASE] = b'\x63\x00'
        with self.assertRaises(ValueError): s.survey(changed)
        with self.assertRaises(ValueError): s.survey(data[:0x14694-s.BASE])

    def test_pins_and_no_partial_leak(self):
        for pin in ('BIN_PIN', 'SOURCE_PIN'):
            with self.subTest(pin=pin), patch.object(s, pin, '0'*64), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(s.main(), 1)
                r = json.loads(out.getvalue()); self.assertFalse(r['bounded_passed']); self.assertNotIn('fallthrough', r)
        real = s.digest
        for position in (2, 3):
            calls = [0]
            def digest(data):
                calls[0] += 1
                return '0'*64 if calls[0] == position + 1 else real(data)
            with self.subTest(post=position), patch.object(s, 'digest', side_effect=digest), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(s.main(), 1)
                r = json.loads(out.getvalue()); self.assertFalse(r['bounded_passed']); self.assertNotIn('fallthrough', r)

    def test_cli(self):
        for flags in ([], ['-O']):
            p = subprocess.run([sys.executable, *flags, s.__file__], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            r = json.loads(p.stdout)
            self.assertTrue(r['bounded_passed']); self.assertFalse(r['passed'])
            self.assertEqual(r['input_sha256_before'], r['input_sha256_after'])

if __name__ == '__main__': unittest.main()
