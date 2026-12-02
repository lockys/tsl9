"""Offline, site-bounded original RV32 execution and independent transition oracle."""
import hashlib
import itertools
import runpy
import sys
import unittest
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CONTROL = runpy.run_path(str(ROOT / 'experiments/tsl9-original-startup/build-v1.py'))['decode_control']
S = 0x2000bf38
R = 0x20001000
TABLE = 0x1a078
MASK = 0xffffffff

def sx(x, n):
    return x - (1 << n) if x & (1 << (n-1)) else x

class CPU:
    def __init__(self, image, memory):
        self.image, self.mem = image, memory.copy()
        self.r = [0]*32
        self.r[10] = R
        self.trace = []
    def run(self, pc, stops):
        for _ in range(150):
            if pc in stops:
                return pc
            if not (0xcedc <= pc < 0xcf96 or 0xd05c <= pc < 0xd07c or 0xd0b2 <= pc < 0xd0cc or 0xd0d4 <= pc < 0xd0de):
                raise ValueError('unexpected fetch %#x' % pc)
            off = pc-0x8000
            width = 4 if self.image[off] & 3 == 3 else 2
            b = self.image[off:off+width]; w = int.from_bytes(b, 'little'); n = pc+width
            r = self.r
            rd, a, breg, f = (w>>7)&31, (w>>15)&31, (w>>20)&31, (w>>12)&7
            if width == 4:
                op = w & 127
                if op == 0x17: r[rd] = (pc+(w & 0xfffff000)) & MASK
                elif op == 0x37: r[rd] = w & 0xfffff000
                elif op == 0x13 and f in (0, 6, 7):
                    imm = sx(w>>20, 12)
                    r[rd] = ({0: lambda: r[a]+imm, 6: lambda: r[a]|imm, 7: lambda: r[a]&imm}[f]()) & MASK
                elif op == 3 and f == 4:
                    addr = (r[a]+sx(w>>20,12)) & MASK
                    r[rd] = self.mem[addr]; self.trace.append(('read', addr, r[rd]))
                elif op == 0x23 and f in (0,2):
                    addr = (r[a]+sx(((w>>25)<<5)|((w>>7)&31),12)) & MASK
                    for i in range(1 if f == 0 else 4):
                        v = (r[breg]>>(8*i))&255; self.mem[addr+i] = v; self.trace.append(('write',addr+i,v))
                elif op == 0x33 and f == 0 and w>>25 == 0x20: r[rd] = (r[a]-r[breg]) & MASK
                elif op == 0x33 and f == 6 and w>>25 == 1:
                    x, y = sx(r[a],32), sx(r[breg],32)
                    r[rd] = (x if y == 0 else (abs(x)%abs(y))*(-1 if x < 0 else 1)) & MASK
                elif op == 0x63 and f in (0,1):
                    if (r[a] == r[breg]) == (f == 0): n = CONTROL(b, pc)[1]
                elif op == 0x6f:
                    n = CONTROL(b, pc)[1]
                    r[rd] = (pc + width) & MASK
                else: raise ValueError('unsupported %x %x' % (pc,w))
            else:
                q, fn = w & 3, w >> 13
                imm = sx(((w>>2)&31)|(((w>>12)&1)<<5),6)
                if q == 1 and fn == 0 and rd: r[rd] = (r[rd]+imm)&MASK
                elif q == 1 and fn == 2 and rd: r[rd] = imm & MASK
                elif q == 1 and fn in (6,7):
                    reg = 8+((w>>7)&7)
                    if (r[reg] == 0) == (fn == 6): n = CONTROL(b,pc)[1]
                elif q == 1 and fn == 5: n = CONTROL(b,pc)[1]
                elif q == 1 and fn == 4 and ((w>>10)&3) == 2:
                    reg = 8+((w>>7)&7); r[reg] &= imm & MASK
                elif q == 1 and fn == 4 and ((w>>10)&3) == 3 and ((w>>5)&3) == 2 and not (w & 0x1000):
                    reg = 8+((w>>7)&7); r[reg] |= r[8+((w>>2)&7)]
                elif q == 2 and fn == 0 and rd and not (w & 0x1000): r[rd] = (r[rd]<<((w>>2)&31)) & MASK
                elif q == 2 and fn == 4 and (w & 0x1000) and rd and ((w>>2)&31): r[rd] = (r[rd]+r[(w>>2)&31])&MASK
                elif w == 0x8082: return 'ret'
                else: raise ValueError('unsupported %x %x' % (pc,w))
            r[0] = 0; pc = n
        raise ValueError('instruction budget')

def oracle(mem):
    m = mem.copy(); tr = []
    def get(a):
        v=m[a]; tr.append(('read',a,v)); return v
    def put(a,v):
        v &= 255; m[a]=v; tr.append(('write',a,v))
    if not get(S): return m,tr,None
    phase = get(S+2); v = get(R+4)
    if phase != 255:
        put(S+2,(phase+1)%3)
        mode = 0 if phase else None
    else: mode = None
    if mode is None:
        count = get(S+3); mode = get(S+1); count=(count-1)&255; put(S+3,count)
        if not count: put(S,0)
    if mode == 5:
        t=get(R+5); v &= 0xffffff8f; put(R+5,(t&~3)|1); put(R+4,v); v=get(R+4)
    else:
        v=(v&~0x70)|((mode&7)<<4); put(R+4,v); v=get(R+4)
    col=(v+1)&15; put(R+4,(v&~15)|col)
    addr=TABLE+16*mode+col; value=get(addr); put(R+3,value)
    return m,tr,addr

def initial(mode, phase, count, record4, record5, enable=1):
    m={S:enable,S+1:mode,S+2:phase,S+3:count}
    m.update({R+i:0 for i in range(6)}); m[R+4]=record4; m[R+5]=record5
    m.update({TABLE+i:(i*37+11)&255 for i in range(4096)})
    return m

class TestLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image=BIN.read_bytes()
        if hashlib.sha256(cls.image).hexdigest()!=SHA: raise ValueError('BIN SHA mismatch')
    def test_setters_and_reader(self):
        total=0
        for entry, mode in [(0xd0b2,5),(0xd0bc,4),(0xd0d4,2)]:
            for phase,count,v,t in itertools.product((0,1,2,254,255),(0,1,2,255),range(256),(0,3,255)):
                m=initial(99,phase,count,v,t); c=CPU(self.image,m)
                self.assertEqual(c.run(entry,{0xd0cc}),0xd0cc)
                self.assertEqual([c.mem[S+i] for i in range(4)],[1,mode,0,1])
                # Vary reader state after store only in a separate reader corpus below.
                expected,tr,addr=oracle(c.mem); c.trace=[]
                self.assertEqual(c.run(0xcedc,{0x12a08}),0x12a08)
                self.assertEqual((c.mem,c.trace),(expected,tr)); self.assertEqual((addr-TABLE)//16,mode)
                c.trace=[]; self.assertEqual(c.run(0xcedc,{0x12a08}),'ret')
                self.assertEqual(c.trace,[('read',S,0)])
                total+=1
        print('setter/reader pairs:',total)
    def test_reader_and_arbitrary_setter(self):
        total=0
        for mode,phase,count,v in itertools.product(range(256),(0,1,2,254,255),(0,1,2,255),range(0,256,17)):
            c=CPU(self.image,initial(0,phase,count,v,3)); c.r[10]=mode; c.r[11]=count; c.r[12]=(-phase)&MASK
            self.assertEqual(c.run(0xd05c,set()),'ret'); self.assertEqual([c.mem[S+i] for i in range(4)],[1,mode,phase,count])
            c.r[10]=R; expected,tr,addr=oracle(c.mem); c.trace=[]
            self.assertEqual(c.run(0xcedc,{0x12a08}),0x12a08); self.assertEqual((c.mem,c.trace),(expected,tr))
            if mode == 255 and phase == 0: self.assertEqual((addr-TABLE)//16,255)
            total+=1
        print('arbitrary-mode reader cases:',total)
    def test_control_and_reserved_encoding(self):
        pc = 0xd0b2
        image = bytearray(self.image)
        image[pc-0x8000:pc-0x8000+4] = bytes.fromhex('ef004000')  # jal ra,+4
        c = CPU(image, initial(0, 0, 1, 0, 0))
        self.assertEqual(c.run(pc, {pc+4}), pc+4)
        self.assertEqual(c.r[1], pc+4)
        image[pc-0x8000:pc-0x8000+2] = bytes.fromhex('0215')  # reserved RV32 c.slli bit 12
        c = CPU(image, initial(0, 0, 1, 0, 0))
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            c.run(pc, set())

    def test_mutations(self):
        for pc in (0xd0c8,0xcf0a,0xcf18,0xcf5a,0xcf74):
            image=bytearray(self.image); image[pc-0x8000:pc-0x8000+4]=b'\0'*4
            c=CPU(image,initial(5,0,1,0,0))
            with self.assertRaises((ValueError,KeyError)):
                c.run(0xd0b2 if pc == 0xd0c8 else 0xcedc,{0xd0cc,0x12a08})

if __name__ == '__main__': unittest.main()
