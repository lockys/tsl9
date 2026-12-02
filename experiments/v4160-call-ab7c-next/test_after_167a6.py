import random
import unittest
import after_167a6 as s

M = 0xffffffff
A = 0x2000bee8


def oracle(regs, memory, returned, changes, writes):
    r = regs.copy(); m = memory.copy(); r[1] = 0xabac
    events = [('call', 0xaba8, 0x167a6, 0xabac), ('return', returned)]
    for k, v in changes.items(): r[k] = v
    m.update(writes)
    pcs = [0xaba8]
    if returned != 0xabac:
        return dict(registers=r, memory=m, events=events, pcs=pcs, pc=returned, boundary='nonreturn', target=None)
    pcs += [0xabac, 0xabb0, 0xabb4, 0xabb6, 0xabb8, 0xabba, 0xabbc, 0xabbe]
    r[15] = 0x2000bbac; m[A] = r[8] & 255
    events.append(('write', A, 1, m[A])); r[10] = 1
    for reg, off in ((1, 12), (8, 8), (9, 4)):
        addr = (r[2]+off)&M
        r[reg] = int.from_bytes(bytes(m[(addr+i)&M] for i in range(4)), 'little')
        events.append(('read', addr, 4, r[reg]))
    r[2] = (r[2]+16)&M
    return dict(registers=r, memory=m, events=events, pcs=pcs, pc=0xabbe, boundary='indirect', target=r[1]&~1)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.BIN.read_bytes(); cls.code = s.decode(cls.data)

    def test_decode(self):
        self.assertEqual(self.code[0xaba8], ('jal', 1, 0xbbfe))
        self.assertEqual(self.code[0xabb0], ('sb', 15, 8, 828))
        for pc, raw in s.RAW.items():
            off = pc-0x8000
            for i in range(len(bytes.fromhex(raw))):
                for bit in range(8):
                    d = bytearray(self.data); d[off+i] ^= 1 << bit
                    with self.assertRaises(ValueError): s.decode(d, False)
            with self.assertRaises(ValueError): s.decode(self.data[:off+len(bytes.fromhex(raw))-1], False)
        d = bytearray(self.data); d[0] ^= 1
        with self.assertRaises(ValueError): s.decode(d)
        with self.assertRaises(ValueError): s.decode(self.data[:-1])
        with self.assertRaises(ValueError): s.run({}, {}, [0]*32, lambda r,m: 0xabac)

    def test_parser_fields(self):
        def parse(w, size): return s.parse(0, w.to_bytes(size, 'little'))
        for rd in (0, 1, 17, 31):
            for imm in (-1048576, -2, 0, 2, 1048574):
                u = imm & 0x1fffff
                w = 0x6f | rd << 7 | ((u >> 20) & 1) << 31 | ((u >> 12) & 255) << 12 | ((u >> 11) & 1) << 20 | ((u >> 1) & 1023) << 21
                self.assertEqual(parse(w, 4), ('jal', rd, imm))
            for imm in (0, 0x12345000, 0xfffff000):
                self.assertEqual(parse(imm | rd << 7 | 0x17, 4), ('auipc', rd, imm))
            for imm in (-32, -1, 0, 31):
                u = imm & 63
                bits = rd << 7 | (u >> 5) << 12 | (u & 31) << 2
                self.assertEqual(parse(0x4001 | bits, 2), ('li', rd, imm))
                self.assertEqual(parse(0x0001 | bits, 2), ('addi', rd, imm))
            for imm in (0, 4, 32, 64, 252):
                bits = rd << 7 | ((imm >> 5) & 1) << 12 | ((imm >> 2) & 7) << 4 | ((imm >> 6) & 3) << 2
                self.assertEqual(parse(0x4002 | bits, 2), ('lwsp', rd, imm))
            self.assertEqual(parse(0x8002 | rd << 7, 2), ('jr', rd))
        for base, src in ((0, 31), (15, 8), (31, 0)):
            for imm in (-2048, -1, 0, 2047):
                u = imm & 4095
                w = 0x23 | base << 15 | src << 20 | (u >> 5) << 25 | (u & 31) << 7
                self.assertEqual(parse(w, 4), ('sb', base, src, imm))
        with self.assertRaises(ValueError): parse(0, 4)

    def test_oracle(self):
        rng = random.Random(0x167a6)
        for sp in [0, 0xfffffff4, 0xfffffff8, 0xffffffff, 0x1000] + [(A-i)&M for i in range(4,16)]:
            for low in (0, 1):
                for returned in (0xabac, 0xabaa):
                    regs = [rng.getrandbits(32) for _ in range(32)]; regs[0] = 0; regs[2] = 0x9000
                    changes = {i:rng.getrandbits(32) for i in range(1,32)}; changes[2] = sp; changes[8] = 0x123456ab
                    writes = {(sp+i)&M:rng.randrange(256) for i in range(4,16)}
                    writes[(sp+12)&M] = (writes[(sp+12)&M] & 254) | low
                    mem = {A:33, 0xdead:66}; original = mem.copy(); before = regs.copy()
                    def callback(r, m):
                        self.assertEqual(r[1], 0xabac)
                        for k,v in changes.items(): r[k] = v
                        m.update(writes)
                        return returned
                    got = s.run(self.code, mem, regs, callback)
                    self.assertEqual(got, oracle(regs, mem, returned, changes, writes))
                    self.assertEqual(mem, original); self.assertEqual(regs, before)

    def test_alias_ra_low_byte_order(self):
        sp = (A - 12) & M
        for low in (0x22, 0x23):
            mem = {(sp+i)&M: 0 for i in range(4, 16)}
            mem.update({(sp+13)&M: 0x56, (sp+14)&M: 0x34, (sp+15)&M: 0x12})
            regs = [0]*32; regs[2] = sp; regs[8] = low
            got = s.run(self.code, mem, regs, lambda r,m: 0xabac)
            self.assertEqual(got['events'][2:], [
                ('write', A, 1, low), ('read', A, 4, 0x12345600 | low),
                ('read', (sp+8)&M, 4, 0), ('read', (sp+4)&M, 4, 0)])
            self.assertEqual(got['target'], 0x12345622)

    def test_invalid_memory_every_boundary(self):
        invalid = [{-1: 0}, {M+1: 0}, {'1': 0}, {True: 0},
                   {123: -1}, {123: 256}, {123: '0'}, {123: True}]
        for returned in (0xabac, 0xabaa):
            for bad in invalid:
                with self.subTest(returned=returned, bad=bad):
                    with self.assertRaises(ValueError):
                        s.run(self.code, bad, [0]*32, lambda r,m: returned)
                    def callback(r, m):
                        m.update(bad)
                        return returned
                    with self.assertRaises(ValueError):
                        s.run(self.code, {}, [0]*32, callback)

    def test_errors(self):
        r = [0]*32
        with self.assertRaises(KeyError): s.run(self.code, {}, r, lambda r,m: 0xabac)
        m = {i:0 for i in range(4,16)}; m[12] = 256
        with self.assertRaises(ValueError): s.run(self.code, m, r, lambda r,m: 0xabac)
        def bad(r,m): r[0] = 1; return 0xabac
        with self.assertRaises(ValueError): s.run(self.code, {}, r, bad)
        with self.assertRaises(ValueError): s.run(self.code, {}, r, lambda r,m: -1)

if __name__ == '__main__': unittest.main()
