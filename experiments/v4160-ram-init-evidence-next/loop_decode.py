"""Restricted RV32 reset-loop decoder; offline, not a firmware emulator."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
LIMIT = 1 << 32


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def add(a, b):
    n = a + b
    if not 0 <= n < LIMIT:
        raise ValueError('address wrap')
    return n


def decode(data):
    """Decode and validate raw bytes independently of the image identity pin."""
    def fetch(pc, size):
        off = pc - BASE
        if off < 0 or off + size > len(data):
            raise ValueError('truncated instruction')
        return int.from_bytes(data[off:off + size], 'little')

    def pair(pc, reg):
        hi, lo = fetch(pc, 4), fetch(pc + 4, 4)
        if hi & 0xfff != (reg << 7 | 0x17) or lo & 0xfffff != (reg << 15 | reg << 7 | 0x13):
            raise ValueError('AUIPC/ADDI operands')
        return add(add(pc, signed(hi & 0xfffff000, 32)), signed(lo >> 20, 12))

    def ins(pc, kind):
        w = fetch(pc, 2 if kind == 'c.addi' else 4)
        if kind == 'c.addi':
            if w & 0xe003 != 1:
                raise ValueError('C.ADDI opcode')
            return (w >> 7 & 31, signed((w >> 2 & 31) | (w >> 12 & 1) << 5, 6))
        opcode, f3 = w & 127, w >> 12 & 7
        rd, rs1, rs2 = w >> 7 & 31, w >> 15 & 31, w >> 20 & 31
        if kind == 'addi' and opcode == 0x13 and f3 == 0:
            return rd, rs1, signed(w >> 20, 12)
        if kind == 'lw' and opcode == 3 and f3 == 2:
            return rd, rs1, signed(w >> 20, 12)
        if kind == 'sw' and opcode == 0x23 and f3 == 2:
            return rs2, rs1, signed((w >> 25 << 5) | (w >> 7 & 31), 12)
        if kind == 'branch' and opcode == 0x63:
            imm = ((w >> 31) << 12 | (w >> 7 & 1) << 11 |
                   (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1)
            return f3, rs1, rs2, add(pc, signed(imm, 13))
        raise ValueError('instruction opcode at %#x' % pc)

    # Complete operand and control-flow contracts, not a byte witness.
    expected = [(0x186c2, 'addi', (11, 3, 0)), (0x186c6, 'addi', (12, 3, 128)),
                (0x186ca, 'branch', (7, 11, 12, 0x186de)),
                (0x186ce, 'lw', (5, 10, 0)), (0x186d2, 'sw', (5, 11, 0)),
                (0x186d6, 'c.addi', (10, 4)), (0x186d8, 'c.addi', (11, 4)),
                (0x186da, 'branch', (6, 11, 12, 0x186ce)),
                (0x186de, 'addi', (10, 3, 128)),
                (0x186ea, 'branch', (7, 10, 11, 0x186f8)),
                (0x186ee, 'sw', (0, 10, 0)), (0x186f2, 'c.addi', (10, 4)),
                (0x186f4, 'branch', (6, 10, 11, 0x186ee))]
    decoded = {}
    for pc, kind, want in expected:
        got = ins(pc, kind)
        if got != want:
            raise ValueError('unexpected %s operands/target at %#x: %r' % (kind, pc, got))
        decoded[pc] = got
    gp, sp = pair(0x186aa, 3), pair(0x186b2, 2)
    src, end = pair(0x186ba, 10), pair(0x186e2, 11)
    if (gp, sp, src, end) != (0x20004000, 0x20010000, 0x1ab60, 0x2000c958):
        raise ValueError('unexpected decoded address')
    start = add(gp, decoded[0x186c2][2])
    copy_end = add(gp, decoded[0x186c6][2])
    zero_start = add(gp, decoded[0x186de][2])
    return {'copy_src': src, 'copy_start': start, 'copy_end': copy_end,
            'zero_start': zero_start, 'zero_end': end,
            'copy_step': decoded[0x186d8][1], 'source_step': decoded[0x186d6][1],
            'zero_step': decoded[0x186f2][1]}


def model(r):
    """Bounded high-level guard/body model, independent of instruction decoding."""
    def walk(start, end, step):
        if not (0 <= start < LIMIT and 0 <= end < LIMIT):
            raise ValueError('range outside 32-bit address space')
        if start % 4 or end % 4 or step != 4 or start > end:
            raise ValueError('invalid range')
        addresses = []
        p = start
        while p < end:
            if len(addresses) >= 10000:
                raise ValueError('model bound exceeded')
            addresses.append(p)
            p = add(p, step)
        if p != end:
            raise ValueError('endpoint mismatch')
        return addresses
    dst = walk(r['copy_start'], r['copy_end'], r['copy_step'])
    source_end = add(r['copy_src'], len(dst) * r['source_step'])
    src = walk(r['copy_src'], source_end, r['source_step'])
    zero = walk(r['zero_start'], r['zero_end'], r['zero_step'])
    return {'copy_source': src, 'copy_dest': dst, 'zero_dest': zero}


def inspect(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    result = decode(data)
    return result, model(result)


if __name__ == '__main__':
    result, trace = inspect(BIN.read_bytes())
    print(result)
    for name, addresses in trace.items():
        print(name, len(addresses), hex(addresses[0]), hex(addresses[-1]))
