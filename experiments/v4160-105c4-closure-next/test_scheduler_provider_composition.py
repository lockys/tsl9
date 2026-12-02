import hashlib
import unittest
import entry9124_probe as entry
import scheduler_provider_composition as c
import test_entry9124_probe as fixtures


class Composition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = entry.image()

    def state(self, old=123):
        f = fixtures.EntryProbeTest()
        r = f.regs(); r[3] = 0x20002000
        m = f.memory(r[2]); f.putword(m, 0x2000be0c, 0x107c0)
        f.putword(m, 0x2000be10, old)
        f.putword(m, 0x40068, 0x4445); f.putword(m, 0x40058, 0x5557)
        f.putword(m, 0x4022c, 0x7779); m[0x200020a6] = 0x42
        return r, m

    def test_two_calls_and_snapshots(self):
        r, m = self.state(); original = m.copy(); calls = []
        def provider(s):
            calls.append(s)
            self.assertEqual(s['registers'][1], s['pc'] + 2)
            rr, mm = s['registers'].copy(), s['memory'].copy()
            if len(calls) == 1:
                rr[8] = 0
                mm[0x200020a6] = 0x67
            else:
                rr[10] = 0
            return dict(return_pc=s['link'], registers=rr, memory=mm)
        out = c.run(self.raw, r, m, provider)
        self.assertEqual([(s['pc'], s['target']) for s in calls], [(0x91b4, 0x4444), (0x922e, 0x5556)])
        self.assertEqual([s['kind'] for s in out['stages']], ['entry','link','provider-return','continuation','link','provider-return','continuation'])
        self.assertEqual(out['stages'][0]['registers'][1], 0x10866)
        self.assertEqual(out['stages'][1]['registers'][1], 0x91b6)
        self.assertEqual(out['stages'][2]['memory'][0x200020a6], 0x67)
        events = out['stages'][3]['events']
        self.assertEqual(events[:3], [(0x91be,'read',0x200020a6,1,0x67), (0x91c8,'write',0x2000be08,1,0), (0x91cc,'write',0x2000be10,4,0)])
        self.assertEqual(out['stop']['pc'], 0x9242)
        self.assertEqual(out['stop']['registers'][10], 1)
        self.assertEqual(m, original)

    def test_stop_and_stage_trace_are_mutation_isolated(self):
        r, m = self.state(0)
        def provider(s):
            return dict(return_pc=s['link'], registers=s['registers'], memory=s['memory'])
        out = c.run(self.raw, r, m, provider)
        stage = out['stages'][-1]['trace']
        stop = out['stop']['trace']
        for index in (2, 3):  # before and after register lists
            with self.subTest(index=index):
                original = stop[0][index][10]
                stage[0][index][10] = original ^ 1
                self.assertEqual(stop[0][index][10], original)
                stop[0][index][10] = original ^ 2
                self.assertEqual(stage[0][index][10], original ^ 1)

    def test_nonzero_s0_stack_and_alias(self):
        r, m = self.state()
        def provider(s):
            rr, mm = s['registers'].copy(), s['memory'].copy()
            rr[8], rr[9], rr[18], rr[19], rr[20] = 256, 2, 0x20003000, 0x87654321, 0x12345678
            rr[3] = 0x20003018 - 166
            rr[2] = 0x20003004
            for i in range(32): mm[rr[2]+i] = 0
            mm[0x20003018] = 0x55
            return dict(return_pc=s['link'], registers=rr, memory=mm)
        out = c.run(self.raw, r, m, provider)
        self.assertEqual((out['stop']['pc'], out['stop']['target']), (0x91fc, 0x7778))
        ev = out['stages'][3]['events']
        self.assertEqual(ev[0], (0x91be,'read',0x20003018,1,0x55))
        self.assertEqual(ev[1], (0x91c8,'write',0x20003018,1,0))
        self.assertEqual(out['stop']['registers'][1], 0x12345678)

    def test_second_direct_return_values_and_mutant(self):
        for a0 in (0, 1, 0xffffffff):
            r,m = self.state(0)
            def provider(s):
                rr = s['registers'].copy(); rr[10] = a0
                return dict(return_pc=s['link'], registers=rr, memory=s['memory'])
            out = c.run(self.raw, r, m, provider)
            self.assertEqual(out['stop']['registers'][10], int(a0 == 0))
        raw = bytearray(self.raw); off = 0x9230-0x8000
        w = int.from_bytes(raw[off:off+4], 'little')
        raw[off:off+4] = ((w & 0xfffff) | (2 << 20)).to_bytes(4, 'little')
        r,m = self.state(0)
        def provider(s):
            rr = s['registers'].copy(); rr[10] = 1
            return dict(return_pc=s['link'], registers=rr, memory=s['memory'])
        with self.assertRaisesRegex(ValueError, 'image identity'): c.run(raw, r, m, provider)
        self.assertEqual(c._execute(raw, r, m, provider, hashlib.sha256(raw).hexdigest())['stop']['registers'][10], 1)
        self.assertEqual(c.run(self.raw, r, m, provider)['stop']['registers'][10], 0)

    def test_fail_closed(self):
        r,m = self.state()
        for response in (None, False, {}, dict(return_pc=0, registers=r, memory=m)):
            with self.subTest(response=response):
                with self.assertRaises(ValueError): c.run(self.raw, r, m, lambda s: response)
        def raises(s): raise RuntimeError('provider failed')
        with self.assertRaisesRegex(RuntimeError, 'provider failed'): c.run(self.raw, r, m, raises)
        def bad_memory(s): return dict(return_pc=s['link'], registers=s['registers'], memory={0x8000: 1})
        with self.assertRaisesRegex(ValueError, 'memory'): c.run(self.raw, r, m, bad_memory)
        def unmapped(s): return dict(return_pc=s['link'], registers=s['registers'], memory={})
        with self.assertRaisesRegex(ValueError, 'unmapped'): c.run(self.raw, r, m, unmapped)


if __name__ == '__main__': unittest.main()
