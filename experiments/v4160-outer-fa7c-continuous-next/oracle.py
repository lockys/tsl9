"""Execute pinned firmware instructions and compare a compiled host model."""
import argparse
import hashlib
import itertools
from pathlib import Path
import subprocess
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
INDEX, COUNT, OUT = 0x2000bf28, 0x2000bf29, 0x20002000
GP, CFG, SP, STOP = 0x20001000, 0x20001100, 0x20003000, 0xfffffffe


class AccessFault(RuntimeError):
    def __init__(self, kind, addr, occurrence, pc, source, events, ram):
        self.kind, self.addr, self.occurrence = kind, addr, occurrence
        self.pc, self.source, self.events = pc, source, list(events)
        self.ram = MappingProxyType(dict(ram))
        super().__init__('%s fault at %#x occurrence %d pc %#x (%s)' %
                         (kind, addr, occurrence, pc, source))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def run(code, case, record, *, last=0, current=0, observer=None):
    code = bytes(code)
    require(hashlib.sha256(code).hexdigest() == SHA, 'image SHA-256 mismatch')
    return _run(code, case, record, last=last, current=current, observer=observer,
                outer_record=record, ret8202=0)


def _run(code, case, record, change_config=None, fault=None, *, observer=None,
         replay=None, decoder_mutation=None, outer_record=None, ret8202=1,
         last=0, current=0):
    require(fault is None or (isinstance(fault, tuple) and len(fault) in (2, 3)
            and fault[0] in ('read', 'write') and type(fault[1]) is int
            and 0 <= fault[1] <= MASK and (len(fault) == 2 or
            (type(fault[2]) is int and fault[2] > 0))), 'invalid fault specification')
    require(len(record) == 12, 'record must be 12 bytes')
    if outer_record is None: outer_record = record
    require(len(outer_record) == 12, 'outer record must be 12 bytes')
    enabled, secondary, config, index, countdown, out = case
    ram = {0x2000bf26: enabled, 0x2000bf25: secondary, INDEX: index,
           COUNT: countdown, OUT: out, CFG + 1: config}
    for i, b in enumerate(CFG.to_bytes(4, 'little')):
        ram[GP + 0x54 + i] = b
    ram[GP + 284] = 0x77
    require(type(last) is int and 0 <= last <= 255 and type(current) is int and 0 <= current <= 255, 'invalid state byte')
    ram[GP + 285] = last
    ram[GP + 286] = current
    for addr in range(SP - 64, SP):
        ram[addr] = 0xa5
    r = [0] * 32
    r[1], r[2], r[3], r[8], r[9], r[10] = STOP, SP, GP, 0x12345678, 0x87654321, OUT
    pc, events = 0xc7e8, []
    if replay is not None:
        pc, registers, memory = replay
        r, ram = list(registers), dict(memory)

    def snapshot(kind, value):
        events.append((kind, value))

    accesses = {}

    def access(kind, addr, n):
        require(0 <= addr <= MASK and addr + n <= MASK + 1,
                'access outside 32-bit address space: %s %#x width %d' % (kind, addr, n))
        for byte_addr in range(addr, addr + n):
            key = (kind, byte_addr)
            accesses[key] = accesses.get(key, 0) + 1
        if fault is not None and fault[0] == kind and addr <= fault[1] < addr + n:
            occurrence = accesses[(kind, fault[1])]
            if len(fault) == 2 or fault[2] == occurrence:
                raise AccessFault(kind, fault[1], occurrence, pc if pc in (0x82a8, 0x12a08, 0xfa7c) else oldpc,
                              'synthetic copy' if pc == 0x82a8 else 'synthetic consumer' if pc in (0x12a08, 0xfa7c) else 'interpreted', events, ram)
        require(all(addr + j in ram for j in range(n)), 'unmapped %s %#x' % (kind, addr))

    def load(addr, n):
        access('read', addr, n)
        return sum(ram[addr + j] << (j * 8) for j in range(n))

    def store(addr, n, value):
        access('write', addr, n)
        require((SP - 64 <= addr and addr + n <= SP) or
                (n == 1 and addr in (INDEX, COUNT, OUT, 0x2000bf26, GP + 284, GP + 285, GP + 286)),
                'unexpected guest write %#x width %d' % (addr, n))
        for j in range(n):
            ram[addr + j] = (value >> (j * 8)) & 255
        if n == 1 and addr in (INDEX, COUNT, OUT, 0x2000bf26, GP + 284):
            snapshot({INDEX: "index", COUNT: "count", OUT: "out", 0x2000bf26: "enable", GP + 284: "gp284"}[addr], value & 255)

    for _ in range(200):
        if pc in (0x12a08, 0xc852):
            return pc, tuple(r), dict(ram), events
        if pc == STOP:
            require(r[2] == SP and r[8] == 0x12345678 and r[9] == 0x87654321, 'ABI restore')
            return pc, tuple(r), dict(ram), events
        if pc == 0xc7aa:
            require(r[10] == 0 and r[1] == 0xc888, 'expiry call')
            snapshot('c7aa', r[10])
        if pc == 0xfaf8:
            snapshot('faf8', r[10])
        if pc == 0x8202:
            require(r[1] == 0xc830 and r[10] == OUT, 'synthetic 8202 arguments')
            snapshot('synthetic 8202', r[10])
            if change_config is not None:
                ram[CFG + 1] = change_config
                snapshot('synthetic config', change_config)
            r[10] = ret8202
            pc = r[1]
            continue
        if pc == 0x82a8:
            outer = r[1] == 0xc83c
            ptr = SP - 28 if outer else SP - 60
            data = outer_record if outer else record
            require((r[1], r[10], r[11], r[12]) == ((0xc83c if outer else 0xc7d4), 1, 8, ptr), 'synthetic copy arguments')
            snapshot('synthetic 82a8', (r[10], r[11], r[12], bytes(data)))
            for i, byte in enumerate(data):
                store(r[12] + i, 1, byte)
            pc = r[1]
            continue
        require((0xc7aa <= pc < 0xc8a2 or 0xfa7c <= pc < 0xfafe) and pc % 2 == 0, 'unexpected PC %#x' % pc)
        if observer is not None:
            observer('before', pc, tuple(r), dict(ram))
        off = pc - 0x8000
        ins = int.from_bytes(code[off:off + 2], 'little')
        width = 2 if ins & 3 != 3 else 4
        require(off + width <= len(code), 'truncated fetch')
        ins = int.from_bytes(code[off:off + width], 'little')
        oldpc, pc = pc, pc + width
        rd, rs1, rs2, f = (ins >> 7) & 31, (ins >> 15) & 31, (ins >> 20) & 31, (ins >> 12) & 7
        if width == 4:
            op = ins & 127
            if op == 0x6f:
                val = (((ins >> 31) & 1) << 20) | (((ins >> 21) & 0x3ff) << 1) | (((ins >> 20) & 1) << 11) | (((ins >> 12) & 255) << 12)
                r[rd] = pc + (2 if decoder_mutation == ('link', oldpc) else 0)
                pc = oldpc + sx(val, 21)
                if decoder_mutation == ('target', oldpc): pc += 2
            elif op == 0x17: r[rd] = oldpc + (ins & 0xfffff000)
            elif op == 0x03 and f in (0, 4):
                value = load((r[rs1] + sx(ins >> 20, 12)) & MASK, 1)
                r[rd] = sx(value, 8) if f == 0 else value
            elif op == 0x13 and f in (0, 6, 7):
                imm = sx(ins >> 20, 12)
                r[rd] = r[rs1] + imm if f == 0 else (r[rs1] | imm if f == 6 else r[rs1] & imm)
            elif op == 0x63 and f == 0:
                imm = (((ins >> 31) & 1) << 12 | ((ins >> 7) & 1) << 11 | ((ins >> 25) & 63) << 5 | ((ins >> 8) & 15) << 1)
                if r[rs1] == r[rs2]: pc = oldpc + sx(imm, 13)
            elif op == 0x23 and f == 0:
                imm = sx(((ins >> 25) << 5) | ((ins >> 7) & 31), 12)
                store((r[rs1] + imm) & MASK, 1, r[rs2])
            elif op == 0x33 and f == 3 and ins >> 25 == 0:
                r[rd] = int(r[rs1] < r[rs2])
            elif op == 0x33 and f == 6 and ins >> 25 == 1:
                a, b = sx(r[rs1], 32), sx(r[rs2], 32)
                require(a >= 0 and b > 0, 'REM outside bounded domain')
                r[rd] = a % b
            else: raise RuntimeError('unsupported 32-bit %#x at %#x' % (ins, oldpc))
        else:
            q, f3 = ins & 3, ins >> 13
            imm = sx(((ins >> 2) & 31) | (((ins >> 12) & 1) << 5), 6)
            if q == 0 and f3 == 0:
                offset = (((ins >> 7) & 15) << 6) | (((ins >> 11) & 3) << 4) | (((ins >> 5) & 1) << 3) | (((ins >> 6) & 1) << 2)
                require(offset != 0, 'reserved C.ADDI4SPN')
                r[8 + ((ins >> 2) & 7)] = r[2] + offset
            elif q == 1 and f3 == 0: r[rd] += imm
            elif q == 1 and f3 == 2: r[rd] = imm
            elif q == 1 and f3 == 3 and rd == 2:
                val = (((ins >> 12) & 1) << 9) | (((ins >> 6) & 1) << 4) | (((ins >> 5) & 1) << 6) | (((ins >> 3) & 3) << 7) | (((ins >> 2) & 1) << 5)
                r[2] += sx(val, 10)
            elif q == 1 and f3 == 4 and ((ins >> 10) & 3) == 2:
                reg = 8 + ((ins >> 7) & 7); r[reg] &= imm
            elif q == 1 and f3 == 4 and ((ins >> 10) & 7) == 3 and ((ins >> 5) & 3) == 2:
                dest = 8 + ((ins >> 7) & 7)
                r[dest] |= r[8 + ((ins >> 2) & 7)]
            elif q == 1 and f3 in (6, 7):
                val = (((ins >> 12) & 1) << 8) | (((ins >> 10) & 3) << 3) | (((ins >> 5) & 3) << 6) | (((ins >> 3) & 3) << 1) | (((ins >> 2) & 1) << 5)
                taken = (r[8 + ((ins >> 7) & 7)] == 0) == (f3 == 6)
                if decoder_mutation == ('invert', oldpc): taken = not taken
                if taken:
                    pc = oldpc + sx(val, 9)
                    if decoder_mutation == ('target', oldpc): pc += 2
            elif q == 1 and f3 in (1, 5):
                val = (((ins >> 12) & 1) << 11) | (((ins >> 11) & 1) << 4) | (((ins >> 9) & 3) << 8) | (((ins >> 8) & 1) << 10) | (((ins >> 7) & 1) << 6) | (((ins >> 6) & 1) << 7) | (((ins >> 3) & 7) << 1) | (((ins >> 2) & 1) << 5)
                if f3 == 1: r[1] = pc + (2 if decoder_mutation == ('link', oldpc) else 0)
                pc = oldpc + sx(val, 12)
                if decoder_mutation == ('target', oldpc): pc += 2
            elif q == 0 and f3 == 2:
                base, dest = 8 + ((ins >> 7) & 7), 8 + ((ins >> 2) & 7)
                offset = (((ins >> 10) & 7) << 3) | (((ins >> 6) & 1) << 2) | (((ins >> 5) & 1) << 6)
                r[dest] = load(r[base] + offset, 4)
            elif q == 2 and f3 == 6:
                offset = (((ins >> 9) & 15) << 2) | (((ins >> 7) & 3) << 6)
                store(r[2] + offset, 4, r[(ins >> 2) & 31])
            elif q == 2 and f3 == 2:
                require(rd != 0, 'reserved C.LWSP rd=x0')
                offset = (((ins >> 12) & 1) << 5) | (((ins >> 4) & 7) << 2) | (((ins >> 2) & 3) << 6)
                r[rd] = load(r[2] + offset, 4)
            elif q == 2 and f3 == 4 and not (ins & 0x1000):
                source = (ins >> 2) & 31
                require(rd != 0, 'reserved or hint C.JR/C.MV rd=x0')
                if source: r[rd] = r[source]
                else: pc = r[rd] & ~1
            else: raise RuntimeError('unsupported compressed %#x at %#x' % (ins, oldpc))
        r = [v & MASK for v in r]; r[0] = 0
        if observer is not None:
            observer('after', oldpc, pc, tuple(r))
    raise RuntimeError('instruction budget exceeded')

