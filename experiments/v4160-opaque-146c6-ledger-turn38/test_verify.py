import contextlib
import io
import json
import unittest
from unittest.mock import patch
import verify as v

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bin = v.snapshot(v.PINS[0])
        v.snapshot(v.PINS[1])

    def test_ledger(self):
        self.assertEqual(v.walk(self.bin), v.EXPECTED)
        for row in v.EXPECTED:
            self.assertEqual(v.decode(self.bin, row[0]), row)

    def test_precise_mutations(self):
        # Each is one bit in the actual BIN; changes list the entire affected field set.
        cases = [(0x146c6,7,{4:14}),(0x146c6,4,{7:64}),
                 (0x146c8,7,{4:15}),(0x146c8,15,{5:11}),(0x146c8,20,{7:31}),
                 (0x146cc,7,{4:11,5:11}),(0x146cc,2,{7:3}),
                 (0x146ce,7,{4:14,5:14}),(0x146ce,2,{7:3}),
                 (0x146d0,7,{4:14,5:14}),(0x146d0,2,{7:3}),
                 (0x146d2,7,{4:14,5:14}),(0x146d2,2,{6:15}),
                 (0x146d4,2,{6:14}),(0x146d4,9,{7:64}),
                 (0x146d6,7,{4:14}),(0x146d6,4,{7:76}),
                 (0x146d8,7,{4:11}),(0x146d8,15,{5:11}),(0x146d8,20,{7:126}),
                 (0x146dc,7,{4:14}),(0x146dc,15,{5:14}),(0x146dc,20,{7:-127}),
                 (0x146e0,7,{4:11,5:11}),(0x146e0,2,{6:14}),
                 (0x146e2,2,{6:11}),(0x146e2,9,{7:76}),
                 (0x146e4,7,{4:0}),(0x146e4,21,{7:-29636,8:0xd320})]
        originals = {r[0]:r for r in v.EXPECTED}
        for pc, bit, fields in cases:
            with self.subTest(pc=hex(pc), bit=bit):
                data = bytearray(self.bin)
                data[pc-v.BASE+bit//8] ^= 1 << (bit % 8)
                expected = list(originals[pc]); expected[1] ^= 1 << bit
                for index, value in fields.items(): expected[index] = value
                self.assertEqual(v.decode(data, pc), tuple(expected))
                self.assertNotEqual(v.walk(data), v.EXPECTED)

    def test_synthetic_errors(self):
        for data, pc in [(b'',0),(b'\x03\x00',0),(b'\x1f\x00\x00\x00',0),
                         (b'\x00\x00',0),(b'\x01\x00',1),(b'\x02\x40',0)]:
            with self.subTest(data=data,pc=pc), self.assertRaises(v.DecodeError):
                v.decode(data,pc,0)
        for limit in (0, 12):
            with self.assertRaisesRegex(v.DecodeError, 'instruction limit'):
                v.walk(self.bin,limit=limit)
        with self.assertRaises(v.DecodeError): v.walk(self.bin,end=v.END-1)
        with self.assertRaisesRegex(v.DecodeError, 'early control transfer'):
            v.walk(bytes.fromhex('ef0000000100'),0,6,0)

    def test_pins_and_exceptions(self):
        real = v.snapshot
        for failure in range(4):
            calls = []
            def snap(spec):
                calls.append(spec)
                if len(calls)-1 == failure: raise OSError('private')
                return real(spec)
            out = io.StringIO()
            with self.subTest(failure=failure), patch.object(v,'snapshot',side_effect=snap), contextlib.redirect_stdout(out):
                self.assertEqual(v.main(),1)
                self.assertFalse(json.loads(out.getvalue())['bounded_passed'])
                self.assertEqual(len(calls),4)
        out = io.StringIO()
        with patch.object(v,'walk',side_effect=RuntimeError('private')), patch.object(v,'snapshot',wraps=real) as snap, contextlib.redirect_stdout(out):
            self.assertEqual(v.main(),1)
            self.assertEqual(snap.call_count,4)
            self.assertFalse(json.loads(out.getvalue())['bounded_passed'])
        for i in range(2):
            path, size, digest = v.PINS[i]
            for spec in ((path,size+1,digest),(path,size,'0'*64)):
                with self.assertRaises(ValueError): v.snapshot(spec)

    def test_main_success_is_global_failure(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(v.main(),1)
        result = json.loads(out.getvalue())
        self.assertFalse(result['passed'])
        self.assertTrue(result['bounded_passed'])
        self.assertEqual(len(result['rows']),13)

if __name__ == '__main__': unittest.main()
