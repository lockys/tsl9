import unittest
import probe
import scan_match_return_tail as m
import scan_match_prefix as prefix
import scan_match_zero_tail as tail
import test_scan_match_nonzero_call as calls
import test_scan_match_zero_tail as tails


class ReturnTail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (probe.ROOT / probe.BIN).read_bytes()
        cls.code = m.code_from_bin(cls.raw)

    def case(self):
        r, mem = calls.Call().case(0x81234567)
        # Provider may replace every register and use an unrelated stack and gp.
        live = [(0x1020304 * i) & 0xffffffff for i in range(32)]
        live[0] = 0; live[2] = 0x1000; live[3] = 0x2000
        live[8] = 33; live[9] = (0x5000 - 12 * 33) & 0xffffffff
        for a in (0x1004, 0x1008, 0x100c, 0x5004, 0x5008, 0x4005c):
            tails.put(mem, a, 0x98765432)
        tails.put(mem, 0x20a6, 0xe7, 1)
        return r, mem, live

    def test_full_state_and_alias(self):
        for alias in (False, True):
            r, mem, live = self.case()
            if alias:
                live[2] = 0x5000
                for a in (0x5004, 0x5008, 0x500c): tails.put(mem, a, 0xabcdef01)
            before = mem.copy()
            boundary = calls.oracle(r, mem)
            def provider(target, regs, ram):
                self.assertEqual((target, tuple(regs), ram), boundary[:3])
                regs[:] = live
                ram[0x20a6] = 0x91
                return 0x90e0
            changed = boundary[2].copy(); changed[0x20a6] = 0x91
            expected = tails.oracle(live, changed)
            expected = expected[:3] + (boundary[3] + expected[3], boundary[4] + expected[4])
            self.assertEqual(m.execute(self.code, r, mem, provider), expected)
            self.assertEqual(mem, before)

    def test_nonreturn_zero_and_exception(self):
        r, mem, live = self.case()
        boundary = calls.oracle(r, mem)
        def stop(target, regs, ram):
            regs[:] = live; ram[0x123] = 4
            return 0xdeadbeee
        result = m.execute(self.code, r, mem, stop)
        changed = boundary[2].copy(); changed[0x123] = 4
        self.assertEqual(result, (0xdeadbeee, tuple(live), changed, boundary[3], boundary[4]))
        def fail(*args): raise RuntimeError('provider fault')
        with self.assertRaisesRegex(RuntimeError, 'provider fault'): m.execute(self.code, r, mem, fail)
        tails.put(mem, 0x1014, 0)
        self.assertEqual(m.execute(self.code, r, mem, fail), calls.oracle(r, mem))

    def test_faults_and_instruction_mutations(self):
        r, mem, live = self.case()
        boundary = calls.oracle(r, mem)
        def provider(target, regs, ram): regs[:] = live; return 0x90e0
        baseline = tails.oracle(live, boundary[2])
        for kind, pc, addr, width in baseline[3]:
            for i in range(width):
                dr = (addr+i,) if kind == 'read' else ()
                dw = (addr+i,) if kind == 'write' else ()
                with self.subTest(pc=pc, byte=i):
                    with self.assertRaises(tail.Fault) as expected: tails.oracle(live, boundary[2], dr, dw)
                    with self.assertRaises(tail.Fault) as actual: m.execute(self.code, r, mem, provider, dr, dw)
                    e = expected.exception
                    self.assertEqual(tails.snapshot(actual.exception),
                        (str(e), e.pc, e.regs, e.mem, boundary[3]+e.events, boundary[4]+e.trace))
        for pc in tail.CODE:
            bad = dict(self.code); bad[pc] = bytes([bad[pc][0] ^ 1]) + bad[pc][1:]
            with self.assertRaises(tail.Fault) as e: m.execute(bad, r, mem, provider)
            self.assertEqual((str(e.exception), e.exception.pc), ('instruction', pc))
        # 0x910e is checked, although it is not executed or appended to trace.
        bad = dict(self.code); bad[0x910e] = b'\x00\x00'
        with self.assertRaises(tail.Fault) as e: m.execute(bad, r, mem, provider)
        self.assertEqual(tails.snapshot(e.exception),
                         ('instruction', 0x910e, baseline[1], baseline[2],
                          boundary[3] + baseline[3], boundary[4] + baseline[4]))
        self.assertNotIn(0x910e, e.exception.trace)
        raw = bytearray(self.raw); raw[0] ^= 1
        with self.assertRaises(ValueError): m.code_from_bin(raw)
        with self.assertRaises(prefix.Fault): m.execute(self.code, r, mem, provider, (0x1014,))

    def test_integration_mutants_full_state(self):
        r, mem, _ = self.case()
        r[2] = 0x1000; r[3] = 0x2000
        tails.put(mem, 0x1010, 0x12345678)
        boundary = calls.oracle(r, mem)
        live = list(boundary[1]); live[20] ^= 0x100
        changed = dict(boundary[2]); changed[0x6000] = 0x77
        def provider(target, regs, ram):
            regs[20] ^= 0x100
            ram[0x6000] = 0x77
            return 0x90e0
        expected_tail = tails.oracle(live, changed)
        expected = expected_tail[:3] + (boundary[3] + expected_tail[3],
                                       boundary[4] + expected_tail[4])
        self.assertEqual(m.execute(self.code, r, mem, provider), expected)
        for mutant in ('discard-regs', 'discard-ram',
                       'drop-prefix-events', 'drop-tail-events'):
            with self.subTest(mutant=mutant):
                self.assertNotEqual(m.execute(self.code, r, mem, provider, _mutant=mutant), expected)

    def test_semantic_mutants(self):
        r, mem, live = self.case()
        boundary = calls.oracle(r, mem)
        good = tails.oracle(live, boundary[2])
        for mutant in ('stride', 'store-width', 'lbu-width', 'swap-stores'):
            try: changed = tail.execute(self.code, live, boundary[2], _mutant=mutant)
            except tail.Fault: continue
            self.assertNotEqual(changed, good, mutant)
        def broken(target, regs, ram):
            regs[:] = live; regs[3] ^= 1
            return 0x90e0
        with self.assertRaises(tail.Fault): m.execute(self.code, r, mem, broken)


if __name__ == '__main__': unittest.main()
