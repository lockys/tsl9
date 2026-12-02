"""Bounded RV32 instruction interpreter for the 167a6 first loop, not a CPU emulator."""
import hashlib
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CONTROL = runpy.run_path(str(ROOT / 'experiments/tsl9-original-startup/build-v1.py'))['decode_control']
START, STOP, MASK = 0x167a6, 0x167de, 0xffffffff


def original():
    data = BIN.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity')
    return data[START-0x8000:STOP-0x8000]


def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits-1)) else x


class CPU:
    def __init__(self, code, memory, read_hook=None, write_hook=None, call_hook=None):
        if len(code) != STOP-START:
            raise ValueError('code length')
        self.code, self.mem = bytes(code), memory.copy()
        self.r = [0]*32
        self.read_hook, self.write_hook, self.call_hook = read_hook, write_hook, call_hook
        self.trace, self.steps, self.accesses = [], [], []

    def read(self, address, size):
        try:
            value = sum(self.mem[address+i] << (8*i) for i in range(size))
        except KeyError as e:
            raise ValueError('missing memory at %#x' % e.args[0]) from e
        self.accesses.append(('read', address, size, value))
        if self.read_hook:
            self.read_hook(self, address, size, value)
        return value

    def write(self, address, size, value):
        for i in range(size):
            self.mem[address+i] = (value >> (8*i)) & 255
        value &= (1 << (size*8))-1
        self.accesses.append(('write', address, size, value))
        if self.write_hook:
            self.write_hook(self, address, size, value)

    def run(self, budget=3000):
        pc = START
        for _ in range(budget):
            if pc == STOP:
                return pc
            if pc < START or pc+2 > STOP or pc & 1:
                raise ValueError('unexpected fetch %#x' % pc)
            off = pc-START
            half = int.from_bytes(self.code[off:off+2], 'little')
            width = 4 if half & 3 == 3 else 2
            if pc+width > STOP:
                raise ValueError('truncated instruction')
            data = self.code[off:off+width]
            w = int.from_bytes(data, 'little'); n = pc+width; r = self.r
            self.steps.append((pc, data.hex()))
            rd, a, b, f = (w>>7)&31, (w>>15)&31, (w>>20)&31, (w>>12)&7
            if width == 4:
                op = w & 127
                if op == 0x13 and f == 0:
                    r[rd] = (r[a]+sx(w>>20,12)) & MASK
                elif op == 3 and f in (2,4):
                    r[rd] = self.read((r[a]+sx(w>>20,12)) & MASK, 4 if f == 2 else 1)
                elif op == 0x63 and f in (0,1):
                    if (r[a] == r[b]) == (f == 0): n = CONTROL(data,pc)[1]
                elif op == 0x6f:
                    target = CONTROL(data,pc)[1]; r[rd] = n
                    if target != 0x155d0 or rd != 1 or self.call_hook is None:
                        raise ValueError('unexpected call %#x' % target)
                    self.trace.append(('call', target, r[10]))
                    self.call_hook(self)
                    n = r[1]
                else: raise ValueError('unsupported %#x %#x' % (pc,w))
            else:
                q, fn = w & 3, w >> 13
                imm = sx(((w>>2)&31)|((w>>12&1)<<5),6)
                if q == 1 and fn == 0 and rd:
                    r[rd] = (r[rd]+imm) & MASK
                elif q == 1 and fn == 2 and rd:
                    r[rd] = imm & MASK
                elif q == 2 and fn == 6:  # c.swsp
                    offset = ((w>>9&15)<<2) | ((w>>7&3)<<6)
                    self.write((r[2]+offset)&MASK, 4, r[(w>>2)&31])
                elif q == 2 and fn == 4 and not (w & 0x1000) and rd and (w>>2&31):
                    r[rd] = r[(w>>2)&31]  # c.mv
                elif q == 2 and fn == 4 and (w & 0x1000) and rd and (w>>2&31):
                    r[rd] = (r[rd]+r[(w>>2)&31]) & MASK
                else: raise ValueError('unsupported %#x %#x' % (pc,w))
            r[0] = 0
            pc = n
        if pc == STOP:
            return pc
        raise ValueError('instruction budget')
