import unittest
import probe
import scan_match_prefix as prefix
import scan_match_nonzero_call as m
import test_scan_match_prefix as fixtures


def oracle(regs, mem, deny=()):
    pc, r, ram, events, trace = fixtures.expected(regs, mem, deny)
    if pc != 0x90de:
        return pc, r, ram, events, trace
    out = list(r)
    target = out[15] & 0xfffffffe
    out[1] = 0x90e0
    return target, tuple(out), ram, events, trace + (0x90de,)


def snapshot(f):
    return str(f), f.pc, f.regs, f.mem, f.events, f.trace


class Call(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (probe.ROOT / probe.BIN).read_bytes()
        cls.code = m.code_from_bin(cls.raw)

    def case(self, target, alias=False):
        r = [(0x12345678 + i * 0x10101) & m.MASK for i in range(32)]
        r[8] = 1
        r[9] = 0x40054 if alias else 0x1000
        ram = {}
        addr = (12 * r[8] + r[9] + 8) & m.MASK
        fixtures.put(ram, addr, target if alias else 0x12345679)
        fixtures.put(ram, 0x40068, target)
        return r, ram

    def test_decode_identity(self):
        self.assertEqual(m.decode_call(self.raw[0x10de:0x10e0]), 15)
        for b in (b'', b'\x82', b'\x02\x90', b'\x82\x87', b'\x83\x97'):
            with self.assertRaises(ValueError): m.decode_call(b)
        raw = bytearray(self.raw); raw[0] ^= 1
        with self.assertRaises(ValueError): m.code_from_bin(raw)
        bad = dict(self.code); bad[0x90de] = b'\x02\x90'
        r, ram = self.case(3)
        with self.assertRaises(prefix.Fault) as f: m.execute(bad, r, ram)
        pc, regs, memory, events, trace = fixtures.expected(r, ram)
        self.assertEqual(snapshot(f.exception),
                         ('instruction', pc, regs, memory, events, trace))
        self.assertEqual(pc, 0x90de)
        self.assertEqual(f.exception.regs[1], r[1])

    def test_targets_and_real_alias(self):
        for target in (0, 1, 2, 3, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff):
            for alias in (False, True):
                with self.subTest(target=target, alias=alias):
                    r, ram = self.case(target, alias)
                    before = ram.copy()
                    got = m.execute(self.code, r, ram)
                    self.assertEqual(got, oracle(r, ram))
                    self.assertEqual(ram, before)
                    if not alias or target:
                        self.assertEqual(got[0], target & 0xfffffffe)
                        self.assertEqual(got[1][1], 0x90e0)
                        self.assertEqual(got[1][15], target)
                        self.assertEqual(got[1][10], target if alias else 0x12345679)
                        self.assertEqual(got[3][0][2], 0x40068 if alias else 0x1014)
                        self.assertEqual(got[3][1][2], 0x40068)
                    else:
                        self.assertEqual(got[0], 0x90e0)  # zero payload bypasses call

    def test_fault_snapshots(self):
        for alias in (False, True):
            for addr in ((0x40068,) if alias else (0x1014, 0x40068)):
                for i in range(4):
                    for missing in (False, True):
                        r, ram = self.case(0x12345679, alias)
                        bad = addr + i
                        if missing: del ram[bad]
                        deny = () if missing else (bad,)
                        with self.subTest(alias=alias, addr=addr, i=i, missing=missing):
                            with self.assertRaises(prefix.Fault) as a: m.execute(self.code, r, ram, deny)
                            with self.assertRaises(prefix.Fault) as b: oracle(r, ram, deny)
                            self.assertEqual(snapshot(a.exception), snapshot(b.exception))
                            self.assertNotIn(0x90de, a.exception.trace)

    def test_semantic_mutants(self):
        r, ram = self.case(0x80000003)
        baseline = oracle(r, ram)
        self.assertEqual(m.execute(self.code, r, ram), baseline)
        for name, index, value in (('no_clear', 0, 0x80000003),
                                   ('wrong_source', 0, 0x12345678),
                                   ('link4', 1, 0x90e2),
                                   ('clobber_a0', 10, 0)):
            with self.subTest(mutant=name):
                got = m.execute(self.code, r, ram, _mutant=name)
                observed = got[0] if index == 0 else got[1][index]
                self.assertEqual(observed, value)
                self.assertNotEqual(got, baseline)


if __name__ == '__main__': unittest.main()
