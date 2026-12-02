"""Bounded synthetic provider-return continuation; no provider or hardware execution."""
import hashlib
import entry9124_probe as p

EXTRA = {0x91ea: 2, 0x91ec: 2, 0x91ee: 2, 0x91f0: 2,
         0x91f2: 2, 0x91f4: 2, 0x91f6: 4, 0x91fa: 2,
         0x91fc: 2, 0x9230: 4}
ALLOWED = set(range(0x91b6, 0x91d0, 2)) | set(range(0x91d0, 0x91fe, 2)) | {0x922c, 0x922e, 0x9230, 0x9234, 0x9236, 0x9238, 0x923a, 0x923c, 0x923e, 0x9240, 0x9242}


def decode(raw, pc):
    p.check(pc in ALLOWED, 'unknown instruction')
    if pc not in EXTRA:
        return p.decode(raw, pc)
    size = EXTRA[pc]; off = pc - 0x8000
    p.check(off >= 0 and off + size <= len(raw), 'truncated')
    h = int.from_bytes(raw[off:off+2], 'little')
    p.check((2 if h & 3 != 3 else 4) == size, 'length')
    if size == 2:
        q, f, rd, rs = h & 3, h >> 13, (h >> 7) & 31, (h >> 2) & 31
        if q == 2 and f == 2 and rd:
            return ('lw', rd, 2, ((h >> 12) & 1)*32 + ((h >> 4) & 7)*4 + ((h >> 2) & 3)*64, 2)
        if q == 1 and f == 3 and rd == 2:
            v = ((h >> 12)&1)<<9 | ((h >> 6)&1)<<4 | ((h >> 5)&1)<<6 | ((h >> 3)&3)<<7 | ((h >> 2)&1)<<5
            p.check(v != 0, 'reserved addi16sp')
            return ('addi', 2, 2, p.sx(v, 10), 2)
        if q == 2 and h & 0xf07f in (0x8002, 0x9002) and rd:
            return ('jalr', 1 if h & 0x1000 else 0, rd, 0, 2)
    else:
        w = int.from_bytes(raw[off:off+4], 'little')
        op, rd, f, rs = w & 127, (w >> 7)&31, (w >> 12)&7, (w >> 15)&31
        if op == 3 and f == 2:
            return ('lw', rd, rs, p.sx(w >> 20, 12), 4)
        if op == 0x13 and f == 3:
            return ('sltiu', rd, rs, p.sx(w >> 20, 12), 4)
    raise ValueError('unsupported encoding')


def run(raw, call_pc, registers, memory):
    return _execute(raw, call_pc, registers, memory, p.SHA256)


def _execute(raw, call_pc, registers, memory, expected_hash):
    p.check(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == expected_hash, 'image identity')
    p.check(call_pc in (0x91b4, 0x922e), 'call site')
    p.check(len(registers) == 32 and all(isinstance(v, int) and 0 <= v <= p.MASK for v in registers) and registers[0] == 0, 'registers')
    p.check(all(isinstance(a, int) and 0 <= a <= p.MASK and isinstance(v, int) and 0 <= v <= 255 and not 0x8000 <= a < 0x8000+len(raw) for a,v in memory.items()), 'memory')
    r, m, pc, trace, events = list(registers), dict(memory), call_pc + 2, [], []
    for _ in range(128):
        ins = decode(raw, pc); op = ins[0]; before = r.copy()
        if op == 'jalr':
            target = (r[ins[2]] + ins[3]) & p.MASK & ~1
            trace.append((pc, ins, before, r.copy()))
            return dict(pc=pc, instruction=ins, target=target, registers=r, memory=m, trace=trace, events=events)
        nxt = (pc + ins[-1]) & p.MASK
        if op == 'addi': r[ins[1]] = (r[ins[2]] + ins[3]) & p.MASK
        elif op == 'lui': r[ins[1]] = ins[2]
        elif op == 'sltiu': r[ins[1]] = int(r[ins[2]] < (ins[3] & p.MASK))
        elif op in ('add', 'mul', 'divu', 'sll'):
            a,b = r[ins[2]],r[ins[3]]
            r[ins[1]] = (a+b if op == 'add' else a*b if op == 'mul' else (a//b if b else p.MASK) if op == 'divu' else a << (b&31)) & p.MASK
        elif op in ('slli','srli'):
            r[ins[1]] = ((r[ins[2]] << ins[3]) & p.MASK) if op == 'slli' else r[ins[2]] >> ins[3]
        elif op in ('lw','lbu','sw','sb'):
            load = op in ('lw','lbu'); width = 4 if op in ('lw','sw') else 1
            addr = (r[ins[2] if load else ins[1]] + ins[3]) & p.MASK
            p.check(addr % width == 0, 'unaligned access')
            aa = [(addr+i)&p.MASK for i in range(width)]
            if load:
                p.check(all(a in m or 0x8000 <= a < 0x8000+len(raw) for a in aa), 'unmapped load')
                v = sum((raw[a-0x8000] if 0x8000 <= a < 0x8000+len(raw) else m[a]) << (8*i) for i,a in enumerate(aa))
                r[ins[1]] = v
            else:
                p.check(all(not 0x8000 <= a < 0x8000+len(raw) for a in aa), 'ROM write')
                p.check(all(a in m for a in aa), 'unmapped store')
                v = r[ins[2]] & (p.MASK if width == 4 else 255)
                for i,a in enumerate(aa): m[a] = (v >> (8*i)) & 255
            events.append((pc, 'read' if load else 'write', addr, width, v))
        elif op in ('beq','bne'):
            if (r[ins[1]] == r[ins[2]]) == (op == 'beq'): nxt = ins[3]
        elif op == 'jump': nxt = ins[1]
        else: raise ValueError('operation')
        r[0] = 0
        trace.append((pc, ins, before, r.copy()))
        pc = nxt
    raise ValueError('step limit')
