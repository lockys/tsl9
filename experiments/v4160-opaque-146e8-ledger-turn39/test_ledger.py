import contextlib
import io
import json
import sys
import unittest
from unittest.mock import patch
import ledger


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary, cls.source = ledger.read_inputs()

    def test_reference(self):
        result = ledger.survey(self.binary, self.source)
        self.assertEqual(result['records'], ledger.EXPECTED)
        self.assertEqual(result['records'][-1][-1], 0xd4e0)
        self.assertEqual(result['live_in_registers'], ['a0','sp'])
        self.assertEqual([m['access'] for m in result['memory_order']], ['load','store'])

    def test_semantic_bits(self):
        # Literal bit-to-value weights, independent of the decoder's extraction.
        # A negative weight denotes a signed immediate's sign bit.
        cases = [
            ((0x146e8,0x890d,2,'c.andi',10,10,None,3,None,None),
             {'both': {7:1,8:2,9:4}, 'imm': {2:1,3:2,4:4,5:8,6:16,12:-32}}),
            ((0x146ea,0x01c51793,4,'slli',15,10,None,28,None,None),
             {'rd': {7:1,8:2,9:4,10:8,11:16}, 'rs1': {15:1,16:2,17:4,18:8,19:16}, 'imm': {20:1,21:2,22:4,23:8,24:16}}),
            ((0x146ee,0x4516,2,'c.lwsp',10,2,None,68,('load',32,2,68),None),
             {'rd': {7:1,8:2,9:4,10:8,11:16}, 'imm': {2:64,3:128,4:4,5:8,6:16,12:32}}),
            ((0x146f0,0xd0000737,4,'lui',14,None,None,0xd0000000,None,None),
             {'rd': {7:1,8:2,9:4,10:8,11:16}, 'imm': dict(zip(range(12,32), (1 << n for n in range(12,32))))}),
            ((0x146f4,0x177d,2,'c.addi',14,14,None,-1,None,None),
             {'both': {7:1,8:2,9:4,10:8,11:16}, 'imm': {2:1,3:2,4:4,5:8,6:16,12:-32}}),
            ((0x146f6,0x8d79,2,'c.and',10,10,14,None,None,None),
             {'both': {7:1,8:2,9:4}, 'rs2': {2:1,3:2,4:4}}),
            ((0x146f8,0x8d5d,2,'c.or',10,10,15,None,None,None),
             {'both': {7:1,8:2,9:4}, 'rs2': {2:1,3:2,4:4}}),
            ((0x146fa,0xc2aa,2,'c.swsp',None,2,10,68,('store',32,2,68),None),
             {'rs2': {2:1,3:2,4:4,5:8,6:16}, 'imm': {7:64,8:128,9:4,10:8,11:16,12:32}}),
            ((0x146fc,0xde5f80ef,4,'jal',1,None,None,-29212,None,0xd4e0),
             {'rd': {7:1,8:2,9:4,10:8,11:16}, 'imm': {12:4096,13:8192,14:16384,15:32768,16:65536,17:131072,18:262144,19:524288,20:2048,21:2,22:4,23:8,24:16,25:32,26:64,27:128,28:256,29:512,30:1024,31:-1048576}}),
        ]
        indices = {'rd': (4,), 'rs1': (5,), 'rs2': (6,), 'both': (4,5), 'imm': (7,)}
        for baseline, fields in cases:
            pc, raw, length = baseline[:3]
            self.assertEqual(ledger.decode(raw.to_bytes(length, 'little'), pc), baseline)
            for field, bits in fields.items():
                for bit, weight in bits.items():
                    with self.subTest(pc=hex(pc), field=field, bit=bit):
                        changed = raw ^ (1 << bit)
                        expected = list(baseline)
                        expected[1] = changed
                        delta = -weight if raw & (1 << bit) else weight
                        for index in indices[field]:
                            expected[index] += delta
                        if field == 'imm' and expected[8] is not None:
                            expected[8] = (*expected[8][:3], expected[7])
                        if field == 'imm' and expected[9] is not None:
                            expected[9] = (pc + expected[7]) & 0xffffffff
                        self.assertEqual(ledger.decode(changed.to_bytes(length, 'little'), pc), tuple(expected))

    def test_window_guard_each_bit(self):
        for bit in range(len(ledger.WINDOW)*8):
            altered = bytearray(ledger.WINDOW)
            altered[bit//8] ^= 1 << (bit%8)
            binary = bytearray(self.binary)
            binary[ledger.START-ledger.BASE:ledger.END-ledger.BASE] = altered
            with self.subTest(bit=bit):
                with self.assertRaises(ValueError):
                    ledger.survey(binary, self.source)

    def test_bad_encodings(self):
        for raw, error in ((b'', 'unaligned or truncated'), (b'\x00\x00', 'unsupported compressed instruction'), (b'\x01\x00', 'reserved or hint c.addi'), (b'\x01\x07', 'reserved or hint c.addi'), (b'\x7f\x00\x00\x00', 'unsupported length or truncated'), (b'\x13\x00', 'unsupported length or truncated'), (b'\x02\x40', 'reserved c.lwsp')):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, '^' + error + '$'):
                ledger.decode(raw, 0)
        with self.assertRaises(ValueError):
            ledger.decode(b'\x0d\x89', 1)
        with self.assertRaises(ValueError):
            ledger.survey(self.binary, self.source.replace(b'c.andi a0, 3', b'c.andi a0, 2'))

    def test_pins_and_finally(self):
        valid = (self.binary, self.source)
        bad_bin = (self.binary+b'x', self.source)
        bad_source = (self.binary, self.source+b'x')
        for sequence in ([bad_bin,valid], [bad_source,valid], [valid,bad_bin,valid], [valid,bad_source,valid], [valid,valid,bad_bin], [valid,valid,bad_source]):
            with self.subTest(sequence=sequence.index(next(x for x in sequence if x != valid))), patch.object(ledger,'read_inputs',side_effect=sequence), patch.object(sys,'argv',['ledger']), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ledger.main(),1)
                self.assertFalse(json.loads(out.getvalue())['bounded_passed'])
        with patch.object(ledger,'read_inputs',side_effect=[valid,valid,bad_bin]), patch.object(ledger,'survey',side_effect=RuntimeError('survey error')), patch.object(sys,'argv',['ledger']), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(ledger.main(),1)
            self.assertEqual(len(json.loads(out.getvalue())['errors']),2)
        for args in (['ledger'], ['ledger','--help'], ['ledger','unexpected']):
            with patch.object(ledger,'read_inputs',return_value=valid), patch.object(sys,'argv',args), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(ledger.main(),1)
                self.assertFalse(json.loads(out.getvalue())['passed'])


if __name__ == '__main__':
    unittest.main()
