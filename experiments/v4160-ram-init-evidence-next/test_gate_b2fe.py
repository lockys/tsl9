import unittest
import gate_b2fe as gate


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = gate.BIN.read_bytes()
        cls.code = gate.inspect(cls.data)

    def test_all_bytes_and_aliases(self):
        # Equal input addresses necessarily have one shared byte, not two inputs.
        for gp, a0 in ((0x20004000,0x20005000), (0xffffff80,0xfffffffd),
                       (0xffffff80,(0xffffff80+199-3)&gate.MASK),
                       (0xffffff80,(0xffffff80+352-3)&gate.MASK)):
            ka = (a0+3)&gate.MASK; sa = (gp+199)&gate.MASK
            flag = (gp+352)&gate.MASK
            for raw in range(256):
                for state in range(256):
                    if ka == sa and raw != state:
                        continue
                    memory = {flag: 0xa7, ka: raw, sa: state}
                    for ra in (0x12345679,):
                        actual = gate.run(self.code,memory,gp,a0,ra)
                        expected = gate.oracle(memory,gp,a0,ra)
                        self.assertEqual(actual,expected,(gp,a0,raw,state))

    def test_identity(self):
        for data in (self.data[:-1], self.data[:-1]+bytes([self.data[-1]^1])):
            with self.assertRaises(ValueError): gate.inspect(data)

    def test_each_instruction_each_bit_direct_decode(self):
        for ins in self.code:
            pc = ins[0]; off = pc-0x8000
            size = 4 if self.data[off]&3 == 3 else 2
            for bit in range(size*8):
                data = bytearray(self.data); data[off+bit//8] ^= 1 << (bit%8)
                with self.subTest(pc=hex(pc),bit=bit):
                    with self.assertRaises(ValueError): gate.decode(data)

    def test_address_wrap_and_return_targets(self):
        gp = 0xffffff80; a0 = 0xfffffffd
        for raw,state,ret in ((0,4,0xb320),(5,255,0xb334),(5,4,0xb370),
                              (4,3,0xb370),(4,4,None),(0,3,None)):
            memory = {(a0+3)&gate.MASK:raw,(gp+199)&gate.MASK:state}
            result = gate.run(self.code,memory,gp,a0,0xffffffff)
            self.assertEqual(result,gate.oracle(memory,gp,a0,0xffffffff))
            self.assertEqual(result[3],ret)
            self.assertEqual(result[2],0xb340 if ret is None else 0xfffffffe)


if __name__ == '__main__': unittest.main()
