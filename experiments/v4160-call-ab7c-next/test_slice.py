import random
import unittest
import slice as subject

M = 0xffffffff
ADDR = 0x2000bee8

def oracle(memory, registers):
    r = registers.copy(); mem = memory.copy(); trace = []
    sp = (r[2] - 16) & M
    for offset, reg in ((4,9),(12,1),(8,8)):
        a = (sp + offset) & M; v = r[reg]
        trace.append(('write',a,4,v))
        for j in range(4): mem[(a+j)&M] = (v >> (8*j)) & 255
    v = mem[ADDR]
    if not isinstance(v, int) or not 0 <= v <= 255: raise ValueError('byte')
    trace.append(('read',ADDR,1,v))
    r[2] = sp; r[9] = v
    if v != r[10]:
        r[8] = r[10]
        return dict(registers=r,memory=mem,trace=trace,pc=0xab92,boundary='call',target=0x8202)
    r[10] = 0
    for offset, reg in ((12,1),(8,8),(4,9)):
        a = (sp+offset)&M
        v = int.from_bytes(bytes(mem[(a+i)&M] for i in range(4)), 'little')
        trace.append(('read',a,4,v)); r[reg] = v
    r[2] = (sp+16)&M
    return dict(registers=r,memory=mem,trace=trace,pc=0xabbe,boundary='indirect',target=r[1]&~1)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = subject.BIN.read_bytes(); cls.code = subject.decode(cls.data)

    def test_tamper_and_truncation(self):
        for pc, h in subject.INS.items():
            off = pc-0x8000
            for j in range(len(bytes.fromhex(h))):
                for bit in range(8):
                    b = bytearray(self.data); b[off+j] ^= 1<<bit
                    with self.assertRaises(ValueError): subject.decode(b, False)
            with self.assertRaises(ValueError): subject.decode(self.data[:off+len(bytes.fromhex(h))-1], False)
        with self.assertRaises(ValueError): subject.decode(self.data[:-1])
        b = bytearray(self.data); b[0] ^= 1
        with self.assertRaises(ValueError): subject.decode(b)
        with self.assertRaises(ValueError): subject.run({}, {}, [0]*32)

    def test_shared_memory(self):
        rng = random.Random(4160)
        # Include every byte and caller's possible five-bit values; alias every
        # byte in the three stack slots, plus address wrapping.
        for sp in [0x1000, 0, 8] + [(ADDR - i + 16)&M for i in range(4,16)]:
            for v in range(256):
                for arg in (v, (v+1)&255, v&31):
                    r = [rng.getrandbits(32) for _ in range(32)]; r[0]=0; r[2]=sp; r[10]=arg; r[1]=0xb000
                    mem = {ADDR:v, 0x1234:42}; before=mem.copy(); original=r.copy()
                    self.assertEqual(subject.run(self.code,mem,r),oracle(mem,r))
                    self.assertEqual(mem,before); self.assertEqual(r,original)
        for arg in range(32):
            for v in range(256):
                r=[0]*32; r[2]=0x1000; r[10]=arg; r[1]=0xb000
                self.assertEqual(subject.run(self.code,{ADDR:v},r),oracle({ADDR:v},r))

    def test_return_address_boundaries(self):
        for ra in (0, 1, 0xfffffffe, 0xffffffff, 0xb000, 0xb001):
            for byte, arg in ((42, 42), (42, 43)):
                with self.subTest(ra=ra, byte=byte, arg=arg):
                    r = [0]*32; r[2] = 0x1000; r[1] = ra; r[10] = arg
                    result = subject.run(self.code, {ADDR: byte}, r)
                    self.assertEqual(result['registers'][1], ra)
                    if byte == arg:
                        self.assertEqual((result['pc'], result['boundary'], result['target']),
                                         (0xabbe, 'indirect', ra & ~1))
                    else:
                        self.assertEqual((result['pc'], result['boundary'], result['target']),
                                         (0xab92, 'call', 0x8202))

    def test_full_width_a0_comparison(self):
        for arg in (0x100, 0xffffffff, 0x12340000, 0x8000002a):
            for byte in (0, arg & 255):
                with self.subTest(arg=arg, byte=byte):
                    r = [0]*32; r[2] = 0x1000; r[1] = 0xb001; r[10] = arg
                    result = subject.run(self.code, {ADDR: byte}, r)
                    self.assertEqual((result['pc'], result['boundary'], result['target']),
                                     (0xab92, 'call', 0x8202))
                    self.assertEqual(result['registers'][1], 0xb001)
                    self.assertEqual(result['registers'][8], arg)
                    self.assertEqual(result['registers'][10], arg)

    def test_missing_invalid(self):
        r=[0]*32; r[2]=0x1000
        for mem in ({}, {ADDR:256}, {ADDR:-1}):
            with self.assertRaises((KeyError, ValueError)): subject.run(self.code,mem,r)

if __name__ == '__main__': unittest.main()
