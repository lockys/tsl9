"""Finite, pinned RV32/RVC continuation from the call at 0xaba8."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
RAW = {0xaba8:'efb0f03f', 0xabac:'97170020', 0xabb0:'238e8732',
       0xabb4:'0545', 0xabb6:'b240', 0xabb8:'2244', 0xabba:'9244',
       0xabbc:'4101', 0xabbe:'8280'}


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def parse(pc, b):
    """Decode only the instruction forms needed here; not a general decoder."""
    w = int.from_bytes(b, 'little')
    if len(b) == 4 and w & 127 == 0x6f:
        imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
        return ('jal', (w >> 7) & 31, signed(imm, 21))
    if len(b) == 4 and w & 127 == 0x17:
        return ('auipc', (w >> 7) & 31, w & 0xfffff000)
    if len(b) == 4 and w & 127 == 0x23 and (w >> 12) & 7 == 0:
        imm = ((w >> 25) << 5) | ((w >> 7) & 31)
        return ('sb', (w >> 15) & 31, (w >> 20) & 31, signed(imm, 12))
    if len(b) == 2 and w & 0xe003 == 0x4001:
        return ('li', (w >> 7) & 31, signed(((w >> 12) & 1) << 5 | ((w >> 2) & 31), 6))
    if len(b) == 2 and w & 0xe003 == 0x4002:
        return ('lwsp', (w >> 7) & 31, ((w >> 12) & 1) << 5 | ((w >> 4) & 7) << 2 | ((w >> 2) & 3) << 6)
    if len(b) == 2 and w & 0xe003 == 0x0001:
        return ('addi', (w >> 7) & 31, signed(((w >> 12) & 1) << 5 | ((w >> 2) & 31), 6))
    if len(b) == 2 and w & 0xf07f == 0x8002:
        return ('jr', (w >> 7) & 31)
    raise ValueError('unsupported instruction at %#x' % pc)


def decode(data, pinned=True):
    if pinned and (len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA):
        raise ValueError('firmware identity')
    result = {}
    for pc, raw in RAW.items():
        b = data[pc-0x8000:pc-0x8000+len(bytes.fromhex(raw))]
        if b != bytes.fromhex(raw):
            raise ValueError('instruction whitelist at %#x' % pc)
        result[pc] = parse(pc, b)
    return result


def valid_regs(r):
    if len(r) != 32 or r[0] != 0 or any(not isinstance(v, int) or not 0 <= v <= MASK for v in r):
        raise ValueError('invalid registers')


def valid_memory(m):
    if any(type(k) is not int or not 0 <= k <= MASK or
           type(v) is not int or not 0 <= v <= 255 for k, v in m.items()):
        raise ValueError('invalid memory')


def run(code, memory, registers, callback):
    """Callback receives mutable copied registers and RAM at callee entry; returns PC."""
    expected = {pc: parse(pc, bytes.fromhex(raw)) for pc, raw in RAW.items()}
    if code != expected:
        raise ValueError('unvalidated code')
    valid_regs(registers)
    valid_memory(memory)
    r = list(registers); m = dict(memory); events = []; pcs = [0xaba8]
    _, rd, imm = code[0xaba8]
    r[rd] = 0xabac
    target = (0xaba8 + imm) & MASK
    events.append(('call', 0xaba8, target, r[rd]))
    pc = callback(r, m)
    valid_regs(r)
    valid_memory(m)
    if not isinstance(pc, int) or not 0 <= pc <= MASK:
        raise ValueError('invalid return pc')
    events.append(('return', pc))
    if pc != 0xabac:
        return dict(registers=r, memory=m, events=events, pcs=pcs, pc=pc, boundary='nonreturn', target=None)
    for pc in (0xabac, 0xabb0, 0xabb4, 0xabb6, 0xabb8, 0xabba, 0xabbc, 0xabbe):
        pcs.append(pc); op, *args = code[pc]
        if op == 'auipc':
            rd, imm = args; r[rd] = (pc + imm) & MASK
        elif op == 'sb':
            base, src, imm = args; addr = (r[base] + imm) & MASK
            m[addr] = r[src] & 255; events.append(('write', addr, 1, m[addr]))
        elif op == 'li':
            rd, imm = args; r[rd] = imm & MASK
        elif op == 'lwsp':
            rd, imm = args; addr = (r[2] + imm) & MASK
            values = [m[(addr+i) & MASK] for i in range(4)]
            if any(not isinstance(v, int) or not 0 <= v <= 255 for v in values):
                raise ValueError('invalid byte')
            r[rd] = sum(v << (8*i) for i, v in enumerate(values))
            events.append(('read', addr, 4, r[rd]))
        elif op == 'addi':
            rd, imm = args; r[rd] = (r[rd] + imm) & MASK
        elif op == 'jr':
            return dict(registers=r, memory=m, events=events, pcs=pcs, pc=pc, boundary='indirect', target=r[args[0]] & ~1)
    raise ValueError('missing ret')
