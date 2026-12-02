import hashlib
import unittest
import entry9124_probe as entry
import post_provider_probe as p


def put(m, addr, value):
    for i in range(4): m[(addr+i)&entry.MASK] = (value >> (8*i)) & 255


class PostProvider(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.raw = entry.image()

    def state(self):
        r = [0]*32
        r[2], r[3], r[8], r[9], r[18], r[19], r[20] = 0x20001000, 0x20002000, 0, 2, 0x20003000, 2000, 0x12345678
        m = {r[2]+i: 0 for i in range(32)}
        for i in range(12): m[0x20003018+i] = 0
        m[0x200020a6] = 0x67
        put(m, 0x40058, 0x1021); put(m, 0x4022c, 0x3457)
        for i in range(6): put(m, r[2]+8+4*i, 0x9000+i)
        return r,m

    def test_first_return_zero_and_full_s0_nonzero(self):
        for s0 in (0, 1, 256):
            with self.subTest(s0=s0):
                r,m = self.state(); r[8] = s0
                out = p.run(self.raw, 0x91b4, r, m)
                self.assertEqual((out['pc'], out['target']), (0x922e, 0x1020) if s0 == 0 else (0x91fc, 0x3456))
                self.assertEqual(out['events'][:3], [(0x91be,'read',0x200020a6,1,0x67), (0x91c8,'write',0x20003018,1,s0&255), (0x91cc,'write',0x20003020,4,0x12345678)])
                self.assertEqual(out['registers'][10:13], [0x67,4,3200])
                if s0: self.assertEqual(out['registers'][1], 0x9005)

    def test_alias_read_before_write_and_stack_alias(self):
        r,m = self.state(); r[8] = 256; r[3] = 0x20003018-166
        r[2] = 0x20003004
        for i in range(32): m.setdefault(r[2]+i, 0)
        m[0x20003018] = 0x55
        put(m, r[2]+28, 0xdeadbeef)
        out = p.run(self.raw, 0x91b4, r, m)
        self.assertEqual(out['events'][0], (0x91be,'read',0x20003018,1,0x55))
        self.assertEqual(out['registers'][10], 0x55)
        self.assertEqual(out['registers'][1], 0x12345678) # slot+8 aliases saved ra

    def test_second_return_live_sp_and_a0(self):
        for a0 in (0,1,0xffffffff):
            r,m = self.state(); r[10] = a0; r[1] = 0x8888
            out = p.run(self.raw, 0x922e, r, m)
            self.assertEqual((out['pc'], out['target'], out['registers'][10]), (0x9242, 0x9004, int(a0 == 0)))
            self.assertEqual([e[2] for e in out['events']], [r[2]+i for i in (28,24,20,16,12,8)])
            self.assertEqual(out['registers'][2], r[2]+32)
            self.assertEqual(out['registers'][1], 0x9005)

    def test_entry_probe_to_synthetic_return(self):
        import test_entry9124_probe as fixture
        f = fixture.EntryProbeTest(); r = f.regs(); r[3] = 0x20002000
        m = f.memory(r[2]); f.putword(m, 0x2000be0c, 0x107c0)
        f.putword(m, 0x2000be10, 123); f.putword(m, 0x40068, 0x4445)
        first = entry.run(self.raw, r, m, True)
        self.assertEqual((first['pc'], first['target']), (0x91b4, 0x4444))
        post = first['registers'].copy(); post[8] = 256; post[1] = 0xabcdef01
        post[2] = 0x20001000
        memory = first['memory'].copy()
        for i in range(32): memory[post[2]+i] = 0
        memory[0x200020a6] = 0x42
        put(memory, 0x4022c, 0x1235)
        out = p.run(self.raw, first['pc'], post, memory)
        self.assertEqual((out['pc'], out['target']), (0x91fc, 0x1234))
        self.assertEqual(out['registers'][1], 0)  # fresh synthetic stack, not injected ra

    def test_rehashed_mutant_and_fail_closed(self):
        r,m = self.state(); r[10] = 0
        raw = bytearray(self.raw); off = 0x9230-0x8000
        w = int.from_bytes(raw[off:off+4], 'little')
        raw[off:off+4] = ((w & 0xfffff) | (2 << 20)).to_bytes(4,'little')
        with self.assertRaisesRegex(ValueError, 'image identity'): p.run(raw, 0x922e, r, m)
        changed = p._execute(raw, 0x922e, r, m, hashlib.sha256(raw).hexdigest())
        r[10] = 1
        self.assertEqual(p.run(self.raw, 0x922e, r, m)['registers'][10], 0)
        self.assertEqual(p._execute(raw, 0x922e, r, m, hashlib.sha256(raw).hexdigest())['registers'][10], 1)
        raw[off:off+4] = b'\x7f\x00\x00\x00'
        with self.assertRaisesRegex(ValueError, 'unsupported encoding'): p._execute(raw, 0x922e, r, m, hashlib.sha256(raw).hexdigest())
        del m[r[2]+28]
        with self.assertRaisesRegex(ValueError, 'unmapped load'): p.run(self.raw, 0x922e, r, m)


if __name__ == '__main__': unittest.main()
