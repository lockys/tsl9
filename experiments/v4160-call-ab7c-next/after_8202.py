"""Finite RV32 continuation from the synthetic return at 0xab96."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
INS = {0xab92:'efd00fe7', 0xab96:'19c9', 0xab98:'13056009',
       0xab9c:'63669400', 0xaba0:'63f68400', 0xaba4:'13057009',
       0xaba8:'efb0f03f', 0xabac:'97170020', 0xabb0:'238e8732',
       0xabb4:'0545', 0xabb6:'b240', 0xabb8:'2244', 0xabba:'9244',
       0xabbc:'4101', 0xabbe:'8280'}


def decode(data, pinned=True):
    if pinned and (len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA):
        raise ValueError('firmware identity')
    for pc, raw in INS.items():
        b = bytes.fromhex(raw); off = pc - 0x8000
        if data[off:off + len(b)] != b:
            raise ValueError('unexpected instruction at %#x' % pc)
    return dict(INS)


def run(code, memory, registers):
    """Inputs are the complete state *after* an injected return to 0xab96.

    No ABI preservation, reachability, or behavior of 0x8202 is assumed.
    Call and ret boundaries stop before executing the transfer.
    """
    if code != INS:
        raise ValueError('unvalidated code')
    if len(registers) != 32 or registers[0] != 0 or any(not isinstance(v, int) or not 0 <= v <= MASK for v in registers):
        raise ValueError('invalid registers')
    r = list(registers); mem = dict(memory); trace = []; pcs = [0xab96]
    if r[10] != 0:
        pcs += [0xab98, 0xab9c]; r[10] = 150
        if r[8] < r[9]:
            pcs.append(0xaba8)
            return dict(registers=r, memory=mem, trace=trace, pcs=pcs, pc=0xaba8, boundary='call', target=0x167a6)
        pcs.append(0xaba0)
        if r[9] < r[8]:
            pcs += [0xaba4, 0xaba8]; r[10] = 151
            return dict(registers=r, memory=mem, trace=trace, pcs=pcs, pc=0xaba8, boundary='call', target=0x167a6)
    pcs += [0xabac, 0xabb0, 0xabb4, 0xabb6, 0xabb8, 0xabba, 0xabbc, 0xabbe]
    r[15] = (0xabac + 0x20001000) & MASK
    addr = (r[15] + 828) & MASK
    mem[addr] = r[8] & 255; trace.append(('write', addr, 1, r[8] & 255))
    r[10] = 1
    for reg, offset in ((1, 12), (8, 8), (9, 4)):
        addr = (r[2] + offset) & MASK
        values = [mem[(addr + i) & MASK] for i in range(4)]
        if any(not isinstance(v, int) or not 0 <= v <= 255 for v in values):
            raise ValueError('invalid byte')
        r[reg] = sum(v << (8 * i) for i, v in enumerate(values))
        trace.append(('read', addr, 4, r[reg]))
    r[2] = (r[2] + 16) & MASK
    return dict(registers=r, memory=mem, trace=trace, pcs=pcs, pc=0xabbe, boundary='indirect', target=r[1] & ~1)
