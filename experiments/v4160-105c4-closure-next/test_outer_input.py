import unittest
import outer_input_probe as p

class OuterInput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = p.image()

    def state(self, mode=3, ident=540):
        r = [0]*32
        r[2], r[8], r[10], r[1] = 0x4000, 0x1234, 0x5000, 0x7770
        ram = {x: 0 for x in range(0x3ff0,0x4000)}
        ram.update({0x5000: ident & 255, 0x5001: ident >> 8, 0x2000bfb5: mode})
        return r, ram

    def test_path(self):
        r, m = self.state()
        out, m, trace = p.run(self.raw, r, m)
        self.assertEqual((out[10],out[8],out[1],out[2]),(0x5000,0x1234,0x7770,0x4000))
        self.assertIn(0x14d34, [x[0] for x in trace])
        self.assertEqual([x[0] for x in trace][-4:], [0x153f0,0x153f2,0x153f4,0x153f6])
        self.assertEqual(p.decode(self.raw,0x153ea)[1:5], (1,15,14,0x14da2))

    def test_unknown_edges(self):
        for mode, ident in [(4,540),(7,540),(3,169),(3,541)]:
            r,m = self.state(mode,ident)
            with self.assertRaises(ValueError): p.run(self.raw,r,m)

    def test_mutations(self):
        # Branch register, immediate, opcode, source assignment, call, table.
        for pc, bit in [(0x153ea,15),(0x153ea,8),(0x153ea,0),(0x14d34,2),(0x14d36,12),(p.TABLE+12,0)]:
            raw = bytearray(self.raw); raw[pc-0x8000+bit//8] ^= 1 << (bit%8)
            r,m = self.state()
            with self.subTest(pc=hex(pc),bit=bit), self.assertRaises(ValueError): p.run(raw,r,m)

    def test_alias_and_mapping(self):
        r,m = self.state(); del m[0x5001]
        with self.assertRaises(ValueError): p.run(self.raw,r,m)
        r,m = self.state(); r[10] = 0x3ff8
        # The prologue overwrites the aliased input with saved s0.
        with self.assertRaises(ValueError): p.run(self.raw,r,m)

    def test_rom_overlap(self):
        # The prologue's saved-register slots include the selected table entry.
        r,m = self.state(); r[2] = p.TABLE + 20
        m.update({x: 0 for x in range(r[2]-16, r[2])})
        with self.assertRaises(ValueError): p.run(self.raw,r,m)
        # Even unused synthetic RAM must not shadow ROM, including its edges.
        for addr in (0x8000, p.TABLE+12, 0x8000+len(self.raw)-1):
            r,m = self.state(); m[addr] = 0
            with self.subTest(addr=hex(addr)), self.assertRaises(ValueError):
                p.run(self.raw,r,m)
        # Input reads cannot use ROM as RAM even without a mapped byte.
        r,m = self.state(); r[10] = p.TABLE
        with self.assertRaises(ValueError): p.run(self.raw,r,m)

    def test_fragment_assumption(self):
        r,m = self.state(); r[8] = 0x5000; r[2] = 0x3ff0
        out,_,_ = p.run(self.raw,r,m,start=0x153da)
        self.assertEqual(out[10],0x5000)

if __name__ == '__main__': unittest.main()
