import runpy
import tempfile
import unittest
from pathlib import Path
import first_loop_cpu as p
import existing_link

MODEL = runpy.run_path(str(p.ROOT / 'experiments/v4160-167a6-first-loop-candidate/verify.py'))['model']
GP, SP, A, B = 0x20000000, 0x20010000, 0x20020000, 0x20021000
SLOT = GP + 96


def put(m, a, value):
    for i in range(4): m[a+i] = (value >> (8*i)) & 255


def fixture():
    m = {}
    put(m, SLOT, A)
    for base in (A, B):
        m.update({base+i: 0 for i in range(256)})
    m.update({A:7, A+1:11, B+2:7, B+3:22, A+252:7, A+253:33})
    return m


def execute(code, event=7, budget=3000):
    events = []
    def read(c, addr, size, value):
        events.append(('read', addr, size, value))
        if addr == A:
            put(c.mem, SLOT, B)
            c.mem[A+1] = 12
    def write(c, addr, size, value):
        events.append(('write', addr, size, value))
    def call(c):
        events.append(('dispatch', 0x155d0, c.r[10]))
        if c.r[10] == 22: put(c.mem, SLOT, A)
        # RV32 ABI: t0-t6 and a0-a7 are volatile; ra is the return link.
        for reg in (5, 6, 7, *range(10, 18), 28, 29, 30, 31):
            c.r[reg] = 0xcafe0000 + reg
    c = p.CPU(code, fixture(), read_hook=read, write_hook=write, call_hook=call)
    c.r[2], c.r[3], c.r[10] = SP, GP, event
    for i in (1,8,9,18,19,20,21): c.r[i] = 0x12340000+i
    c.run(budget)
    return c, events


def oracle(event):
    m = fixture()
    events = [('write', SP-32+off, 4, 0x12340000+reg)
              for reg, off in ((8,24),(9,20),(18,16),(19,12),(1,28),(20,8),(21,4))]
    def snapshot():
        v = sum(m[SLOT+i] << (8*i) for i in range(4))
        events.append(('read', SLOT, 4, v)); return v
    def read(base, off):
        v = m[base+off]; events.append(('read', base+off, 1, v))
        if base == A and off == 0:
            put(m, SLOT, B); m[A+1] = 12
        return v
    def dispatch(v):
        events.append(('dispatch', 0x155d0, v))
        if v == 22: put(m, SLOT, A)
    MODEL(event, snapshot, read, dispatch)
    return events


class FirstLoopTests(unittest.TestCase):
    def test_original_and_linked(self):
        original = p.original()
        with tempfile.TemporaryDirectory() as d:
            for mode in ('c', 'cpp'):
                linked = bytes.fromhex(existing_link.probe(mode, Path(d))['bytes'])[:p.STOP-p.START]
                for code in (original, linked):
                    for event in (7, 0, 255, 263, 0xffffffff):
                        cpu, trace = execute(code, event)
                        self.assertEqual(trace, oracle(event))
                        self.assertEqual(sum(x[:3] == ('read', SLOT, 4) for x in trace), 127)
                        self.assertEqual(cpu.accesses, [x for x in trace if x[0] != 'dispatch'])
                        self.assertGreaterEqual(len(cpu.steps), 700)
                        self.assertEqual(cpu.r[2], SP-32)
                        for reg, off in ((1,28),(8,24),(9,20),(18,16),(19,12),(20,8),(21,4)):
                            self.assertEqual(sum(cpu.mem[SP-32+off+i] << (8*i) for i in range(4)), 0x12340000+reg)
                    self.assertEqual([x[2] for x in execute(code)[1] if x[0] == 'dispatch'], [12,22,33])
        cpu, trace = execute(original)
        print('127 snapshots; dispatch 12, 22, 33; original and in-place ELF C/C++')
        print('event trace:', trace)
        print('saved frame:', {hex(SP-32+off): hex(sum(cpu.mem[SP-32+off+i] << (8*i) for i in range(4))) for off in (4,8,12,16,20,24,28)})

    def test_controls(self):
        code = p.original()
        with self.assertRaisesRegex(ValueError, 'budget'): execute(code, budget=100)
        c = p.CPU(code, {}); c.r[2] = SP; c.r[3] = GP
        with self.assertRaisesRegex(ValueError, 'missing memory'): c.run()
        for pc in (0x167a6, 0x167c2, 0x167cc, 0x167d4, 0x167da):
            bad = bytearray(code); off = pc-p.START; bad[off:off+2] = b'\0\0'
            with self.assertRaises(ValueError, msg=hex(pc)): execute(bad)
        # Valid encodings: change loop limit, slot load offset, call argument,
        # JAL destination, and a stack-save offset respectively.
        for name, pc, mask, expected_error in (
            ('loop limit 254->252', 0x167be, 0x00200000, None),
            ('slot offset 0->4', 0x167c2, 0x00400000, 'missing memory'),
            ('slot width word->byte', 0x167c2, 0x00006000, 'missing memory'),
            ('table width byte->word', 0x167c8, 0x00006000, None),
            ('argument offset 1->0', 0x167d0, 0x00100000, None),
            ('JAL target', 0x167d4, 0x00200000, 'unexpected call'),
            ('stack save offset', 0x167a8, 0x0200, None),
        ):
            with self.subTest(name=name):
                bad = bytearray(code); off = pc-p.START
                width = 2 if pc == 0x167a8 else 4
                word = int.from_bytes(bad[off:off+width], 'little') ^ mask
                bad[off:off+width] = word.to_bytes(width, 'little')
                if expected_error:
                    with self.assertRaisesRegex(ValueError, expected_error):
                        execute(bad)
                else:
                    _, trace = execute(bad)
                    self.assertNotEqual(trace, oracle(7))


if __name__ == '__main__': unittest.main()
