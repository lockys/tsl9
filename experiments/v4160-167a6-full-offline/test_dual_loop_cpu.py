import runpy
import tempfile
import unittest
from pathlib import Path
import dual_loop_cpu as p
import existing_link

MODEL = runpy.run_path(str(p.first.ROOT / 'experiments/v4160-167a6-dual-table-candidate/verify.py'))['model']
GP, A, B, C = 0x20000000, 0xfffffffc, 0x20020000, 0x20021000
SLOTS = (GP+100, GP+104)


def put(m, addr, value):
    for i in range(4): m[(addr+i)&p.MASK] = value >> (8*i) & 255


def fixture(high):
    m = {}
    for base in (A, B, C):
        for i in range(253): m[(base+i)&p.MASK] = 0
    for base in (A, C):
        for i in (1, 2, 35):
            m[(base+i*7)&p.MASK] = 5
            m[(base+i*7+1)&p.MASK] = high
    put(m, SLOTS[0], A); put(m, SLOTS[1], B)
    return m


def run(code, event, high=0xff, model=False):
    m = fixture(high); events = []
    def rd(addr, size):
        try: value = sum(m[(addr+i)&p.MASK] << (8*i) for i in range(size))
        except KeyError as e: raise ValueError('missing memory') from e
        events.append(('read', addr, size, value))
        if addr == (A+7)&p.MASK:
            put(m, SLOTS[0], C)
        if addr == (A+8)&p.MASK:
            m[addr] = 0
        return value
    def dispatch(table, index):
        events.append(('call', 0x1798a, table, index))
        if (table, index) == (0, 1): put(m, SLOTS[1], C)
    if model:
        MODEL(event, lambda t: rd(SLOTS[t], 4),
              lambda base, off: rd((base+off)&p.MASK, 1), dispatch)
        return events
    def read_hook(cpu, addr, size, value):
        # Share precisely the CPU's memory with the synthetic environment.
        rd(addr, size)
    def call_hook(cpu, pc, target):
        dispatch(cpu.r[10], cpu.r[11])
        for reg in (5, 6, 7, *range(10, 18), 28, 29, 30, 31):
            cpu.r[reg] = 0xcafe0000+reg
    cpu = p.CPU(code, m, read_hook, call_hook)
    m = cpu.mem
    cpu.r[3], cpu.r[9] = GP, event
    cpu.run()
    return events, cpu


class Tests(unittest.TestCase):
    def test_original_and_inplace(self):
        with tempfile.TemporaryDirectory() as d:
            codes = [p.original()]
            for mode in ('c', 'cpp'):
                data = bytes.fromhex(existing_link.probe(mode, Path(d))['bytes'])
                codes.append(data[p.START-0x167a6:p.STOP-0x167a6])
            for code in codes:
                for high in (0, 1, 2, 3, 0xfe, 0xff):
                    for event in (5, 261, 517, 0xffffffff):
                        with self.subTest(high=high, event=event):
                            trace, cpu = run(code, event, high)
                            self.assertEqual(trace, run(code, event, high, True))
                            self.assertEqual(cpu.accesses, [x for x in trace if x[0] == 'read'])
                            self.assertEqual(len(cpu.accesses), 210)
                            self.assertEqual([(x[1], x[2], x[3]) for x in cpu.calls], [x[1:] for x in trace if x[0] == 'call'])
            trace, cpu = run(codes[0], 261)
            self.assertEqual([x[2:] for x in trace if x[0] == 'call'], [(0,1),(1,1),(0,2),(1,2),(0,35),(1,35)])
            self.assertEqual({x[0] for x in cpu.calls}, {0x16810, 0x16836})
            self.assertTrue(any(x[1] < 0x100 for x in cpu.accesses))

    def test_controls_and_mutations(self):
        code = p.original()
        with self.assertRaisesRegex(ValueError, 'missing memory'):
            c = p.CPU(code, {}); c.r[3] = GP; c.run()
        with self.assertRaisesRegex(ValueError, 'budget'):
            c = p.CPU(code, fixture(3)); c.r[3] = GP; c.run(3)
        # Valid semantic changes and invalid opcodes must either differ or fail closed.
        for pc, mask, width in ((0x167ea, 0x00100000, 4), (0x167ee, 0x00006000, 4),
                                (0x167fc, 0x00100000, 4), (0x16808, 0x0008, 2),
                                (0x16810, 0x00200000, 4), (0x16840, 0x0004, 2),
                                (0x16842, 0x00001000, 4), (0x167de, 0xffff, 2)):
            with self.subTest(pc=hex(pc)):
                bad = bytearray(code); off = pc-p.START
                bad[off:off+width] = (int.from_bytes(bad[off:off+width], 'little') ^ mask).to_bytes(width, 'little')
                try: trace, _ = run(bad, 261, 0xff)
                except ValueError: continue
                self.assertNotEqual(trace, run(code, 261, 0xff, True))


if __name__ == '__main__': unittest.main()
