import runpy
import sys
import unittest

if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('use -I -S -B')
m = runpy.run_path(__file__.replace('test_proof.py', 'proof.py'))
data = m['IMAGE'].read_bytes()

class StaticChecks(unittest.TestCase):
    def test_image(self):
        self.assertIn('=0', m['decode'](data)['store'])

    def test_every_window_bit(self):
        for pc, raw in m['WINDOWS'].items():
            for i in range(len(raw)):
                for bit in range(8):
                    mutant = bytearray(data)
                    mutant[pc - m['BASE'] + i] ^= 1 << bit
                    with self.assertRaises(ValueError):
                        m['decode'](mutant, identity=False)

    def test_hash_outside_window(self):
        mutant = bytearray(data)
        mutant[0] ^= 1
        with self.assertRaises(ValueError):
            m['decode'](mutant)
        m['decode'](mutant, identity=False)

    def test_exact_fields(self):
        def w(pc, n=4): return int.from_bytes(data[pc-0x8000:pc-0x8000+n], 'little')
        b = m['branch'](w(0xa858), 0xa858)
        for mask in (1 << 12, 1 << 15, 1 << 20, 1 << 8):
            self.assertNotEqual(m['branch'](w(0xa858) ^ mask, 0xa858), b)
        c = m['cb'](w(0xa85e,2), 0xa85e)
        for mask in (1 << 13, 1 << 7, 1 << 3):
            self.assertNotEqual(m['cb'](w(0xa85e,2) ^ mask, 0xa85e), c)
        for hi, lo in ((w(0xa870)^128,w(0xa874)), (w(0xa870),w(0xa874)^(1<<20)), (w(0xa870),w(0xa874)^(1<<12))):
            with self.assertRaises(ValueError): m['pair'](hi,lo,0xa870,True,15)
        self.assertNotEqual(m['pair'](w(0xa870), w(0xa874)^(1<<7), 0xa870,True,15), 0x2000bed5)
        self.assertNotEqual(m['cj'](w(0xa8a4,2) ^ (1<<3),0xa8a4),0xa870)
        self.assertNotEqual(m['jal'](w(0xa8a0) ^ (1<<7),0xa8a0),(1,0x167a6))

if __name__ == '__main__': unittest.main()
