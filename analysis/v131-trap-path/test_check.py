import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('check', Path(__file__).with_name('check.py'))
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fw = c.FW.read_bytes()
        cls.raw = c.HEX.read_bytes()
        cls.mem = c.source['parse'](cls.raw)
        cls.candidate = bytes(cls.mem[p] for p in range(0x40000, 0x6ea66))

    def reject_operand(self, fw=None, candidate=None, mem=None):
        with self.assertRaises((ValueError, AssertionError)):
            c.operands(self.fw if fw is None else fw,
                       self.candidate if candidate is None else candidate,
                       self.mem if mem is None else mem)

    def test_actual(self):
        self.assertTrue(c.gate(self.fw, self.raw))

    def test_hash_rejects(self):
        with self.assertRaises(ValueError): c.gate(self.fw + b'X', self.raw)
        with self.assertRaises(ValueError): c.gate(self.fw, self.raw + b'X')

    def test_mtvec_and_handoff_mutations(self):
        for addr in (0x18718, 0x1871c, 0x18730):
            fw = bytearray(self.fw); fw[addr - 0x8000] ^= 4
            self.reject_operand(fw=bytes(fw))

    def test_vector_and_handler_mutations(self):
        for addr in (0x8040, 0x8044, 0x18738, 0x1873c, 0x804c):
            fw = bytearray(self.fw); fw[addr - 0x8000] ^= 1
            self.reject_operand(fw=bytes(fw))

    def test_helper_and_hole_mutations(self):
        candidate = bytearray(self.candidate); candidate[0x40280 - 0x40000] ^= 1
        self.reject_operand(candidate=bytes(candidate))
        mem = dict(self.mem); mem[0x6eb2c] = 0
        self.reject_operand(mem=mem)
        mem = dict(self.mem); del mem[0x6eaa4]
        self.reject_operand(mem=mem)

if __name__ == '__main__': unittest.main()
