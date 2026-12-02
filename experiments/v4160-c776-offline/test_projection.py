import unittest
import check
import projection as p


class Memory:
    def __init__(self, words):
        self.data = {((address + i) & p.MASK): ((value >> (8 * i)) & 255)
                     for address, value in words for i in range(4)}
        self.events = []

    def read32(self, addr):
        value = sum(self.data[(addr + i) & p.MASK] << (8 * i) for i in range(4))
        self.events.append(('read', addr, value))
        return value

    def write32(self, addr, value):
        self.events.append(('write', addr, value))
        for i in range(4):
            self.data[(addr + i) & p.MASK] = (value >> (8 * i)) & 255


class Projection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.asserted_handoff = check.inspect(check.IMAGE.read_bytes())

    def test_original_handoff_and_ordinary_return(self):
        self.assertEqual(self.asserted_handoff, (0x2000c290, 0xc6a8))
        regs = dict(sp=0x20001000, gp=0x20004000, ra=0x12345679,
                    a0=0x55, a1=1, a2=2, a5=3, s0=0xdeadbeef)
        memory = Memory([(0x4004c, 0x1235)])
        called, target = p.enter(regs, memory)
        self.assertEqual(regs['sp'], 0x20001000)
        self.assertEqual(target, 0x1234)
        self.assertEqual(called, dict(sp=0x20000ff0, gp=0x20004000, ra=0xc78a,
                                      a0=0x200040dc, a1=0x55, a2=7, a5=0x1235, s0=0xdeadbeef))
        result, target = p.resume(called, memory)
        self.assertEqual((result['ra'], result['sp'], result['a0'], target),
                         (0x12345679, 0x20001000, 0x2000c290, 0xc6a8))
        self.assertEqual(memory.events, [('read', 0x4004c, 0x1235),
                                         ('write', 0x20000ffc, 0x12345679),
                                         ('read', 0x20000ffc, 0x12345679)])

    def test_provider_replaces_sp_and_saved_return(self):
        regs = dict(sp=0x100, gp=0xffffff80, ra=1, a0=0x1234)
        memory = Memory([(0x4004c, 0xffffffff), (8, 0x98765432)])
        called, target = p.enter(regs, memory)
        self.assertEqual((target, called['a0']), (0xfffffffe, 0x5c))
        called.update(sp=0xfffffffc, a1=0xaabbccdd)
        result, target = p.resume(called, memory)
        self.assertEqual((result['sp'], result['ra'], result['a1'], target),
                         (12, 0x98765432, 0xaabbccdd, 0xc6a8))
        self.assertEqual(memory.events[-1], ('read', 8, 0x98765432))

    def test_provider_overwrites_saved_ra_and_gp(self):
        regs = dict(sp=0x1000, gp=0x2000, ra=0xaaaa, a0=3)
        memory = Memory([(0x4004c, 0x1002)])
        called, target = p.enter(regs, memory)
        self.assertEqual(target, 0x1002)  # bit 1 is retained
        memory.write32(0xffc, 0x10203041)  # explicit synthetic provider write
        called['gp'] = 0xfffffffc
        result, target = p.resume(called, memory)
        self.assertEqual((result['ra'], result['gp'], result['sp'], target),
                         (0x10203041, 0xfffffffc, 0x1000, 0xc6a8))
        self.assertEqual(memory.events[-1], ('read', 0xffc, 0x10203041))

    def test_saved_frame_aliases_provider_slot_after_read(self):
        regs = dict(sp=0x40050, gp=0, ra=0x87654321, a0=2)
        memory = Memory([(0x4004c, 0x1001)])
        called, target = p.enter(regs, memory)
        self.assertEqual(target, 0x1000)
        self.assertEqual(memory.events, [('read', 0x4004c, 0x1001),
                                         ('write', 0x4004c, 0x87654321)])
        result, _ = p.resume(called, memory)
        self.assertEqual(result['ra'], 0x87654321)

    def test_bad_input_rejected_before_memory_access(self):
        memory = Memory([(0x4004c, 0x10)])
        for bad in (None, -1, 0x100000000, True):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'invalid register: gp'):
                p.enter(dict(sp=0, gp=bad, ra=1, a0=1), memory)
        self.assertEqual(memory.events, [])
        with self.assertRaisesRegex(ValueError, 'invalid register: sp'):
            p.resume({}, memory)
        self.assertEqual(memory.events, [])

    def test_missing_read_propagates_without_later_write(self):
        memory = Memory([])
        with self.assertRaises(KeyError):
            p.enter(dict(sp=0, gp=0, ra=1, a0=1), memory)
        self.assertEqual(memory.events, [])
        with self.assertRaises(KeyError):
            p.resume(dict(sp=0), memory)


if __name__ == '__main__':
    unittest.main()
