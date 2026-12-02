import unittest
from model import Machine, MissingRead

class Tests(unittest.TestCase):
    def state(self, gp=0x1000, sp=0x2000, ra=0x33445566):
        r = [0]*32
        r[3], r[2], r[1] = gp, sp, ra
        return r

    def test_nonzero_two_reads(self):
        m = Machine(self.state(), {0x117a: 4})
        self.assertEqual(m.run(lambda _: self.fail('unexpected call')), 0x33445566)
        self.assertEqual(m.r[10], 4)
        self.assertEqual([e for e in m.events if e[0]=='read'], [('read',0x117a,1,4)]*2)

    def test_provider_and_live_registers(self):
        m = Machine(self.state(), {0x117a: 0, 0x317a: 9, 0x400c: 0x78, 0x400d: 0x56, 0x400e: 0x34, 0x400f: 0x12})
        def provider(s):
            self.assertEqual(s.r[10:14], [0x176a0,0,100,0])
            s.r[3], s.r[2] = 0x3000, 0x4000
            return 0x17bb4
        self.assertEqual(m.run(provider), 0x12345678)
        self.assertEqual((m.r[2],m.r[10]), (0x4010,9))

    def test_alias_and_nonreturn(self):
        # sp-4 aliases gp+377; clear overwrites low byte of the saved RA.
        m = Machine(self.state(gp=0x1000, sp=0x117d), {0x117a: 0})
        self.assertEqual(m.run(lambda _: 0x17bb4), 0x33445500)
        m = Machine(self.state(), {0x117a: 0})
        self.assertIsNone(m.run(lambda _: None))
        self.assertEqual(m.r[2], 0x1ff0)

    def test_wrap_and_missing(self):
        m = Machine(self.state(gp=0xfffffe87, sp=0), {1: 0})
        self.assertEqual(m.run(lambda _: 0x17bb4), 0x33445566)
        self.assertEqual(m.r[2], 0)
        m = Machine(self.state(), {})
        with self.assertRaises(MissingRead): m.run(lambda _: None)
        self.assertEqual(m.events, [('missing', 0x117a)])

    def test_missing_saved_word_retains_provider_changes(self):
        m = Machine(self.state(), {0x117a: 0})
        def provider(s):
            s.r[2] = 0x4000
            s.mem[0x400c] = 0x12
            return 0x17bb4
        with self.assertRaises(MissingRead):
            m.run(provider)
        self.assertEqual(m.pc, 0x17bb6)
        self.assertEqual(m.r[2], 0x4000)
        self.assertEqual(m.events[-1], ('missing', 0x400d))
        self.assertNotIn(('read', 0x400c, 4, 0x12), m.events)

    def test_missing_second_read_preserves_epilogue_load(self):
        m = Machine(self.state(), {0x117a: 0})
        def provider(s):
            del s.mem[0x117a]
            return 0x17bb4
        with self.assertRaises(MissingRead):
            m.run(provider)
        self.assertEqual(m.pc, 0x17bba)
        self.assertEqual(m.r[1], 0x33445566)
        self.assertEqual(m.r[2], 0x1ff0)
        self.assertEqual(m.events[-1], ('missing', 0x117a))

    def test_provider_exception_preserves_partial_synthetic_state(self):
        m = Machine(self.state(), {0x117a: 0})
        def provider(s):
            s.r[0] = 99
            s.mem[0x3333] = 7
            raise RuntimeError('provider failure')
        with self.assertRaisesRegex(RuntimeError, 'provider failure'):
            m.run(provider)
        self.assertEqual((m.pc, m.r[0], m.mem[0x3333]), (0x17bb4, 99, 7))
        self.assertEqual(m.events[-1], ('call', 0x9124, 0x17bb4))

    def test_provider_nonreturn_and_x0_restoration(self):
        m = Machine(self.state(), {0x117a: 0})
        def provider(s):
            s.r[0] = 99
            return 0x1235
        self.assertEqual(m.run(provider), 0x1235)
        self.assertEqual(m.pc, 0x1235)
        self.assertEqual(m.r[0], 0)
        self.assertEqual(m.events[-1], ('call', 0x9124, 0x17bb4))

if __name__ == '__main__': unittest.main()
