"""Bounded RV32I/C interpreter for [0x167de, 0x16846); no device access."""
import first_loop_cpu as first

START, STOP, MASK = 0x167de, 0x16846, 0xffffffff


def original():
    data = first.BIN.read_bytes()
    if len(data) != 76800 or first.hashlib.sha256(data).hexdigest() != first.SHA:
        raise ValueError('BIN identity')
    return data[START-0x8000:STOP-0x8000]


class CPU:
    def __init__(self, code, memory, read_hook=None, call_hook=None):
        if len(code) != STOP-START:
            raise ValueError('code length')
        self.code, self.mem = bytes(code), memory.copy()
        self.r = [0]*32
        self.read_hook, self.call_hook = read_hook, call_hook
        self.steps, self.accesses, self.calls = [], [], []

    def read(self, address, size):
        try:
            value = sum(self.mem[(address+i) & MASK] << (8*i) for i in range(size))
        except KeyError as e:
            raise ValueError('missing memory at %#x' % e.args[0]) from e
        self.accesses.append(('read', address, size, value))
        if self.read_hook:
            self.read_hook(self, address, size, value)
        return value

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
                if op == 0x13 and f in (0, 7):
                    imm = first.sx(w>>20, 12)
                    r[rd] = ((r[a]+imm) if f == 0 else (r[a]&imm)) & MASK
                elif op == 3 and f in (2, 4):
                    r[rd] = self.read((r[a]+first.sx(w>>20, 12)) & MASK, 4 if f == 2 else 1)
                elif op == 0x63 and f in (0, 1):
                    if (r[a] == r[b]) == (f == 0):
                        n = first.CONTROL(data, pc)[1]
                elif op == 0x6f:
                    target = first.CONTROL(data, pc)[1]
                    if target != 0x1798a or rd != 1 or self.call_hook is None:
                        raise ValueError('unexpected call %#x' % target)
                    r[1] = n
                    self.calls.append((pc, target, r[10], r[11]))
                    self.call_hook(self, pc, target)
                    n = r[1]
                else:
                    raise ValueError('unsupported %#x %#x' % (pc, w))
            else:
                q, fn = w & 3, w >> 13
                imm = first.sx(((w>>2)&31)|((w>>12&1)<<5), 6)
                if q == 1 and fn == 0 and rd:
                    r[rd] = (r[rd]+imm) & MASK
                elif q == 1 and fn == 2 and rd:
                    r[rd] = imm & MASK
                elif q == 2 and fn == 0 and rd and not (w & 0x1000):
                    r[rd] = (r[rd] << ((w>>2)&31)) & MASK
                elif q == 1 and fn == 4 and (w>>10&3) == 2:
                    d = 8+(w>>7&7); r[d] &= imm & MASK
                elif q == 1 and fn == 4 and (w>>10&3) == 3 and (w>>12&1) == 0 and (w>>5&3) == 2:
                    d = 8+(w>>7&7); r[d] |= r[8+(w>>2&7)]
                elif q == 1 and fn in (6, 7):
                    reg = 8+(w>>7&7)
                    if (r[reg] == 0) == (fn == 6):
                        imm = ((w>>12&1)<<8)|((w>>10&3)<<3)|((w>>5&3)<<6)|((w>>3&3)<<1)|((w>>2&1)<<5)
                        n = pc+first.sx(imm, 9)
                elif q == 2 and fn == 4 and rd and (w>>2&31):
                    src = r[(w>>2)&31]
                    r[rd] = ((r[rd]+src) if w & 0x1000 else src) & MASK
                else:
                    raise ValueError('unsupported %#x %#x' % (pc, w))
            r[0] = 0
            pc = n
        if pc == STOP:
            return pc
        raise ValueError('instruction budget')
