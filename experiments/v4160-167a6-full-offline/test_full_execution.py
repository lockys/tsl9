"""Continuous, bounded offline execution of the 167a6 section-linked bytes."""
import runpy
import tempfile
import unittest
from pathlib import Path

import existing_link as link
import first_loop_cpu as first

START, END, MASK = 0x167a6, 0x16858, 0xffffffff
GP, SP, A, B, C = 0x20000000, 0x20010000, 0x20020000, 0x20021000, 0x20022000
FIRST = runpy.run_path(str(first.ROOT / 'experiments/v4160-167a6-first-loop-candidate/verify.py'))['model']
DUAL = runpy.run_path(str(first.ROOT / 'experiments/v4160-167a6-dual-table-candidate/verify.py'))['model']
SAVED = ((8,24),(9,20),(18,16),(19,12),(1,28),(20,8),(21,4))
VOLATILE = (5,6,7,*range(10,18),28,29,30,31)


def put(m, address, value, size=4):
    for i in range(size):
        m[(address+i)&MASK] = value >> (8*i) & 255


def fixture(high):
    m = {}
    for base in (A, B, C):
        m.update({base+i: 0 for i in range(256)})
    put(m, GP+96, A); put(m, GP+100, B); put(m, GP+104, B)
    m[A], m[A+1] = 5, 42
    for i in (1, 2, 35):
        m[C+i*7], m[C+i*7+1] = 5, high
    return m


class World:
    def __init__(self, high):
        self.mem, self.events = fixture(high), []

    def read(self, a, size):
        try:
            v = sum(self.mem[(a+i)&MASK] << (8*i) for i in range(size))
        except KeyError as e:
            raise ValueError('missing memory at %#x' % e.args[0]) from e
        self.events.append(('read', a, size, v))
        return v

    def write(self, a, size, v):
        v &= (1 << (8*size))-1
        put(self.mem, a, v, size)
        self.events.append(('write', a, size, v))

    def call(self, target, *args):
        self.events.append(('call', target, *args))
        if target == 0x155d0 and args == (42,):
            # The first-loop callback changes the slot consumed by the second loop.
            self.write(GP+100, 4, C)
        if target == 0x1798a and args == (0, 1):
            self.write(GP+104, 4, C)


def model(event, high):
    w = World(high)
    for reg, off in SAVED:
        w.write(SP-32+off, 4, 0x12340000+reg)
    FIRST(event, lambda: w.read(GP+96, 4),
          lambda base, off: w.read((base+off)&MASK, 1),
          lambda value: w.call(0x155d0, value))
    DUAL(event, lambda table: w.read(GP+100+4*table, 4),
         lambda base, off: w.read((base+off)&MASK, 1),
         lambda table, index: w.call(0x1798a, table, index))
    for reg, off in ((1,28),(8,24),(9,20),(18,16),(19,12),(20,8),(21,4)):
        w.read(SP-32+off, 4)
    return w


class CPU:
    def __init__(self, code, world, event):
        if len(code) != END-START:
            raise ValueError('code length')
        self.code, self.world = bytes(code), world
        self.r = [0]*32
        for reg in (1,8,9,18,19,20,21): self.r[reg] = 0x12340000+reg
        self.r[2], self.r[3], self.r[10] = SP, GP, event
        self.steps, self.return_target = [], None

    def run(self, budget=5000):
        pc, r, mem = START, self.r, self.world
        for _ in range(budget):
            if pc < START or pc+2 > END or pc & 1: raise ValueError('unexpected fetch %#x' % pc)
            off = pc-START
            half = int.from_bytes(self.code[off:off+2], 'little')
            width = 4 if half & 3 == 3 else 2
            if pc+width > END: raise ValueError('truncated instruction')
            data = self.code[off:off+width]
            w = int.from_bytes(data, 'little'); n = pc+width
            self.steps.append((pc, data.hex()))
            rd, a, b, f = (w>>7)&31, (w>>15)&31, (w>>20)&31, (w>>12)&7
            if width == 4:
                op = w & 127
                if op == 0x13 and f in (0,7):
                    imm = first.sx(w>>20, 12)
                    r[rd] = ((r[a]+imm) if f == 0 else (r[a]&imm)) & MASK
                elif op == 3 and f in (2,4):
                    r[rd] = mem.read((r[a]+first.sx(w>>20,12))&MASK, 4 if f == 2 else 1)
                elif op == 0x63 and f in (0,1):
                    if (r[a] == r[b]) == (f == 0): n = first.CONTROL(data,pc)[1]
                elif op == 0x6f:
                    target = first.CONTROL(data,pc)[1]
                    if target not in (0x155d0,0x1798a) or rd != 1: raise ValueError('unexpected call')
                    r[1] = n
                    mem.call(target, *((r[10],) if target == 0x155d0 else (r[10],r[11])))
                    for reg in VOLATILE: r[reg] = 0xcafe0000+reg
                    n = r[1]
                else: raise ValueError('unsupported %#x %#x' % (pc,w))
            else:
                q, fn = w&3, w>>13
                imm = first.sx(((w>>2)&31)|((w>>12&1)<<5),6)
                if q == 1 and fn == 0 and rd: r[rd] = (r[rd]+imm)&MASK
                elif q == 1 and fn == 2 and rd: r[rd] = imm&MASK
                elif q == 1 and fn == 3 and rd == 2:
                    delta = ((w>>12&1)<<9)|((w>>6&1)<<4)|((w>>5&1)<<6)|((w>>3&3)<<7)|((w>>2&1)<<5)
                    if not delta: raise ValueError('reserved addi16sp')
                    r[2] = (r[2]+first.sx(delta,10))&MASK
                elif q == 2 and fn == 0 and rd and not w&0x1000: r[rd] = (r[rd]<<((w>>2)&31))&MASK
                elif q == 2 and fn == 6:
                    offset = ((w>>9&15)<<2)|((w>>7&3)<<6)
                    mem.write((r[2]+offset)&MASK,4,r[(w>>2)&31])
                elif q == 2 and fn == 2 and rd:
                    offset = ((w>>12&1)<<5)|((w>>4&7)<<2)|((w>>2&3)<<6)
                    r[rd] = mem.read((r[2]+offset)&MASK,4)
                elif q == 1 and fn == 4 and (w>>10&3) == 2:
                    d = 8+(w>>7&7); r[d] &= imm&MASK
                elif q == 1 and fn == 4 and (w>>10&3) == 3 and not w&0x1000 and (w>>5&3) == 2:
                    d = 8+(w>>7&7); r[d] |= r[8+(w>>2&7)]
                elif q == 1 and fn in (6,7):
                    reg = 8+(w>>7&7)
                    if (r[reg] == 0) == (fn == 6):
                        jump = ((w>>12&1)<<8)|((w>>10&3)<<3)|((w>>5&3)<<6)|((w>>3&3)<<1)|((w>>2&1)<<5)
                        n = pc+first.sx(jump,9)
                elif w == 0x8082:
                    self.return_target = r[1]&~1
                    return
                elif q == 2 and fn == 4 and rd and (w>>2&31):
                    src = r[(w>>2)&31]
                    r[rd] = ((r[rd]+src) if w&0x1000 else src)&MASK
                else: raise ValueError('unsupported %#x %#x' % (pc,w))
            r[0] = 0
            pc = n
        raise ValueError('instruction budget')


class FullExecution(unittest.TestCase):
    def execute(self, code, event=5, high=3):
        w = World(high); cpu = CPU(code,w,event); cpu.run()
        return cpu, w

    def test_full(self):
        original = first.BIN.read_bytes()[START-0x8000:END-0x8000]
        first.original()  # check full BIN identity
        with tempfile.TemporaryDirectory() as d:
            codes = [original] + [bytes.fromhex(link.probe(mode,Path(d))['bytes']) for mode in ('c','cpp')]
            for code in codes:
                for high in (0,1,2,3,0xfe,0xff):
                    for event in (5,261,517,0xffffffff):
                        with self.subTest(high=high,event=event):
                            cpu,w = self.execute(code,event,high)
                            expected = model(event,high)
                            self.assertEqual(w.events,expected.events)
                            self.assertEqual(w.mem,expected.mem)
                            self.assertEqual(cpu.return_target,0x12340000)
                            self.assertEqual(cpu.r[2],SP)
                            for reg in (1,8,9,18,19,20,21): self.assertEqual(cpu.r[reg],0x12340000+reg)
                            self.assertEqual(cpu.steps[-1][0],0x16856)
                            self.assertIn(0x167de, [x[0] for x in cpu.steps])

    def test_cross_loop_and_key(self):
        code = first.original() + first.BIN.read_bytes()[first.STOP-0x8000:END-0x8000]
        _, w = self.execute(code, 5, 2)
        self.assertIn(('write', GP+100, 4, C), w.events)
        first_call = w.events.index(('call', 0x155d0, 42))
        first_dual_read = w.events.index(('read', GP+100, 4, C))
        self.assertLess(first_call, first_dual_read)
        second_hook = w.events.index(('call', 0x1798a, 0, 1))
        self.assertEqual(w.events[second_hook:second_hook+6], [
            ('call', 0x1798a, 0, 1), ('write', GP+104, 4, C),
            ('read', GP+104, 4, C), ('read', C+7, 1, 5),
            ('read', C+8, 1, 2), ('call', 0x1798a, 1, 1)])
        self.assertEqual((w.mem[B+7], w.mem[B+8]), (0, 0))
        self.assertEqual([e for e in w.events if e[:2] == ('call', 0x1798a)],
                         [('call', 0x1798a, t, i) for i in (1, 2, 35) for t in (0, 1)])
        for event, high, expected in ((5,2,6),(5,3,0),(261,2,0),(261,3,0),(517,3,0)):
            _, world = self.execute(code,event,high)
            self.assertEqual(sum(e[:2] == ('call',0x1798a) for e in world.events), expected)
        cpu = CPU(code, World(2), 5)
        cpu.r[1] = 0x12340003
        cpu.run()
        self.assertEqual(cpu.r[1], 0x12340003)
        self.assertEqual(cpu.return_target, 0x12340002)

    def test_zero_key_many_hits(self):
        code = first.BIN.read_bytes()[START-0x8000:END-0x8000]
        world = World(2)
        for base in (B, C):
            for i in range(1, 36):
                world.mem[base+i*7], world.mem[base+i*7+1] = 0, 2
        CPU(code, world, 0).run()
        calls = [e for e in world.events if e[:2] == ('call', 0x1798a)]
        self.assertEqual(len(calls), 70)
        self.assertEqual(calls, [('call', 0x1798a, t, i)
                                 for i in range(1, 36) for t in (0, 1)])
        reads = [e for e in world.events if e[0] == 'read' and e[2] == 1
                 and (B <= e[1] < B+256 or C <= e[1] < C+256)]
        self.assertEqual(len(reads), 140)
        self.assertEqual(reads[0:2], [('read', B+7, 1, 0), ('read', B+8, 1, 2)])
        self.assertEqual(reads[-2:], [('read', C+245, 1, 0), ('read', C+246, 1, 2)])
        self.assertEqual(reads, [('read', base+i*7+offset, 1, value)
                                 for i in range(1, 36) for base in (B, C)
                                 for offset, value in ((0, 0), (1, 2))])

    def test_negative_controls(self):
        code = bytearray(first.BIN.read_bytes()[START-0x8000:END-0x8000])
        c = CPU(code,World(3),5); c.world.mem.pop(GP+96)
        with self.assertRaisesRegex(ValueError,'missing memory'): c.run()
        with self.assertRaisesRegex(ValueError,'budget'): CPU(code,World(3),5).run(4)
        for pc, mask, width in ((0x167be,0x00200000,4),(0x167d0,0x00100000,4),
                                (0x16840,0x0004,2),(0x16846,0x0004,2)):
            with self.subTest(pc=hex(pc)):
                bad = bytearray(code); i = pc-START
                bad[i:i+width] = (int.from_bytes(bad[i:i+width],'little')^mask).to_bytes(width,'little')
                if pc == 0x16846:
                    with self.assertRaisesRegex(ValueError, 'missing memory'):
                        self.execute(bad)
                else:
                    cpu, w = self.execute(bad)
                    self.assertTrue(w.events != model(5,3).events or cpu.return_target != 0x12340000)


if __name__ == '__main__': unittest.main()
