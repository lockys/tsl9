import unittest

import probe
import scan_match_zero_tail as tail
import scan_match_zero_jump as jump
import test_scan_match_zero_tail as previous


class Jump(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (probe.ROOT / probe.BIN).read_bytes()
        cls.code = jump.code_from_bin(cls.raw)
        cls.fixture = previous.Tail()
        cls.fixture.setUpClass()

    def case(self, slot=0):
        return self.fixture.setup_case(slot)

    def check_jump(self, r, mem):
        expected = previous.oracle(r, mem)
        got = jump.execute(self.code, r, mem)
        self.assertEqual(got, (expected[1][6] & 0xfffffffe, expected[1],
                               expected[2], expected[3], expected[4] + (0x910e,)))
        return got

    def test_targets_and_live_state(self):
        for slot in range(15):
            for value in (0, 1, 2, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff):
                with self.subTest(slot=slot, value=value):
                    r, mem = self.case(slot)
                    previous.put(mem, 0x4005c, value)
                    before = mem.copy()
                    result = self.check_jump(r, mem)
                    self.assertEqual(result[0], value & 0xfffffffe)
                    self.assertEqual(result[1][6], value)
                    self.assertEqual(result[1][1], previous.oracle(r, mem)[1][1])
                    self.assertEqual(mem, before)

    def test_real_provider_alias(self):
        r, mem = self.case(); r = list(r)
        r[8] = 0; r[9] = 0x40058
        previous.put(mem, 0x4005c, 0xdeadbeef)
        previous.put(mem, 0x40060, 0x12345678)
        got = self.check_jump(r, mem)
        self.assertEqual((got[0], got[1][6]), (0, 0))
        self.assertIn(('read', 0x9106, 0x4005c, 4), got[3])
        self.assertEqual(bytes(got[2][0x4005c+i] for i in range(4)), bytes(4))

    def test_faults_and_identity(self):
        r, mem = self.case(3)
        for kind, pc, addr, width in previous.oracle(r, mem)[3]:
            for i in range(width):
                bad = (addr+i) & tail.MASK
                for missing in (False, True):
                    ram = mem.copy()
                    if missing: ram.pop(bad, None)
                    dr = (bad,) if not missing and kind == 'read' else ()
                    dw = (bad,) if not missing and kind == 'write' else ()
                    with self.assertRaises(tail.Fault) as a:
                        jump.execute(self.code, r, ram, dr, dw)
                    with self.assertRaises(tail.Fault) as b:
                        previous.oracle(r, ram, dr, dw)
                    self.assertEqual(previous.snapshot(a.exception), previous.snapshot(b.exception))
        raw = bytearray(self.raw); raw[0] ^= 1
        with self.assertRaises(ValueError): jump.code_from_bin(raw)
        for pc in tail.CODE:
            code = dict(self.code); code[pc] = bytes([code[pc][0] ^ 1]) + code[pc][1:]
            with self.assertRaises(tail.Fault) as ex: jump.execute(code, r, mem)
            self.assertEqual((str(ex.exception), ex.exception.pc), ('instruction', pc))

    def test_mutants(self):
        r, mem = self.case(1); previous.put(mem, 0x4005c, 0x12345679)
        good = self.check_jump(r, mem)
        for mutation in ('uncleared', 'link', 'wrong-source'):
            with self.subTest(mutation=mutation):
                self.assertNotEqual(jump.execute(self.code, r, mem, _mutant=mutation), good)


if __name__ == '__main__':
    unittest.main()
