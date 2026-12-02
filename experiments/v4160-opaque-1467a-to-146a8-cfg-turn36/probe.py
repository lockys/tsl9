#!/usr/bin/env python3
"""Static, bounded RV32C decode; no target execution or emulation."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = 'src/native/receive/ota_dispatch_1467a.inc'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', SRC: '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35'}
START, END = 0x1467a, 0x146ac
RAW = bytes.fromhex('8346610221478547639ae6008347d1020347c102a207d98f93f7f73f1647b706fcff9386f60f758fa207d98fbec2ef803fe4')

def need(condition, message):
    if not condition:
        raise ValueError(message)

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value

def decode(pc, raw):
    w = int.from_bytes(raw, 'little'); n = len(raw)
    rd, rs1, rs2 = (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31
    op, f3 = w & 127, (w >> 12) & 7
    if n == 4 and op == 3 and f3 == 4:
        return ('lbu', rd, rs1, signed(w >> 20, 12))
    if n == 4 and op == 0x13 and f3 in (0, 7):
        return (('addi' if f3 == 0 else 'andi'), rd, rs1, signed(w >> 20, 12))
    if n == 4 and op == 0x37:
        return ('lui', rd, signed(w >> 12, 20))
    if n == 4 and op == 0x63 and f3 == 1:
        imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
        imm = signed(imm, 13)
        return ('bne', rs1, rs2, imm, pc + imm)
    if n == 4 and op == 0x6f:
        imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
        imm = signed(imm, 21)
        return ('jal', rd, imm, pc + imm)
    q, f = w & 3, (w >> 13) & 7
    if n == 2 and q == 1 and f == 2:
        return ('c.li', rd, signed(((w >> 12) & 1) << 5 | ((w >> 2) & 31), 6))
    if n == 2 and q == 2 and f == 0:
        return ('c.slli', rd, ((w >> 12) & 1) << 5 | ((w >> 2) & 31))
    if n == 2 and q == 1 and (w & 0xfc63) in (0x8c61, 0x8c41):
        return ('c.and' if w & 0x20 else 'c.or', 8 + ((w >> 7) & 7), 8 + ((w >> 2) & 7))
    if n == 2 and q == 2 and f == 2:
        return ('c.lwsp', rd, 2, ((w >> 12) & 1) << 5 | ((w >> 4) & 7) << 2 | ((w >> 2) & 3) << 6)
    if n == 2 and q == 2 and f == 6:
        return ('c.swsp', (w >> 2) & 31, 2, ((w >> 9) & 15) << 2 | ((w >> 7) & 3) << 6)
    raise ValueError('unsupported instruction at %#x: %s' % (pc, raw.hex()))

EXPECTED = [
 (0x1467a,'83466102',('lbu',13,2,38)), (0x1467e,'2147',('c.li',14,8)),
 (0x14680,'8547',('c.li',15,1)), (0x14682,'639ae600',('bne',13,14,20,0x14696)),
 (0x14686,'8347d102',('lbu',15,2,45)), (0x1468a,'0347c102',('lbu',14,2,44)),
 (0x1468e,'a207',('c.slli',15,8)), (0x14690,'d98f',('c.or',15,14)),
 (0x14692,'93f7f73f',('andi',15,15,1023)), (0x14696,'1647',('c.lwsp',14,2,68)),
 (0x14698,'b706fcff',('lui',13,-64)), (0x1469c,'9386f60f',('addi',13,13,255)),
 (0x146a0,'758f',('c.and',14,13)), (0x146a2,'a207',('c.slli',15,8)),
 (0x146a4,'d98f',('c.or',15,14)), (0x146a6,'bec2',('c.swsp',15,2,68)),
 (0x146a8,'ef803fe4',('jal',1,-29118,0xd4ea))]

def guard(raw):
    need(raw == RAW, 'exact instruction encoding mismatch')

def listing(raw):
    guard(raw); pc = START; result = []
    while pc < END:
        off = pc - START
        need(off + 2 <= len(raw), 'truncated halfword')
        size = 4 if raw[off] & 3 == 3 else 2
        chunk = raw[off:off+size]
        need(len(chunk) == size, 'truncated instruction')
        result.append((pc, chunk.hex(), decode(pc, chunk)))
        pc += size
    need(pc == END and result == EXPECTED, 'instruction list mismatch')
    return result

def topology(rows):
    # Only these opcodes can occur; reject all unrecognized control transfers.
    need(rows == EXPECTED, 'topology instruction mismatch')
    edges = {}
    for pc, raw, ins in rows:
        next_pc = pc + len(bytes.fromhex(raw))
        if ins[0] == 'bne': edges[pc] = (ins[4], next_pc)
        elif ins[0] == 'jal': edges[pc] = (ins[3],)
        else: edges[pc] = (next_pc,)
    need(edges[0x14682] == (0x14696, 0x14686), 'branch edges')
    need(edges[0x14692] == (0x14696,), 'join')
    need(edges[0x146a8] == (0xd4ea,), 'first call')
    return edges

def snapshot():
    data = {}
    failed = False
    for p in PINS:
        try:
            data[p] = (ROOT / p).read_bytes()
            if hashlib.sha256(data[p]).hexdigest() != PINS[p]:
                failed = True
        except Exception:
            failed = True
    need(not failed, 'input snapshot failed')
    return data

def selftest(raw, rows):
    for bit in range(len(raw)*8):
        changed = bytearray(raw); changed[bit//8] ^= 1 << (bit%8)
        try: guard(changed)
        except ValueError: continue
        raise ValueError('mutation accepted: %d' % bit)
    for index, replacement in [(3, (0x14682,'639ae600',('bne',13,14,20,0x14698))),
                               (8, (0x14692,'93f7f73f',('jal',1,4,0x14696)))]:
        bad = rows.copy(); bad[index] = replacement
        try: topology(bad)
        except ValueError: continue
        raise ValueError('synthetic topology accepted')
    # Signed backward branch immediate and PC-relative calculation, not absolute.
    b = (0xfe069ee3).to_bytes(4, 'little')
    need(decode(0x1000, b) == ('bne',13,0,-4,0xffc), 'branch sign/PC')

def main():
    out = {'passed': False, 'bounded_passed': False}
    if sys.argv[1:]:
        out['error'] = 'unsupported arguments'
    else:
        data = None
        evidence = None
        try:
            data = snapshot()
            raw = data[BIN][START-0x8000:END-0x8000]
            rows = listing(raw); edges = topology(rows); selftest(raw, rows)
            evidence = dict(pins=PINS, instructions=[{'pc':hex(p),'raw':r,'decoded':i} for p,r,i in rows], edges={hex(k):[hex(x) for x in v] for k,v in edges.items()}, mutations=len(raw)*8)
        except Exception:
            out['error'] = 'analysis or input snapshot failed'
        finally:
            try:
                after = snapshot()
                if data is not None:
                    need(after == data, 'inputs changed during analysis')
            except Exception:
                out['error'] = 'input snapshot failed or inputs changed'
                evidence = None
        if evidence is not None and 'error' not in out:
            out.update(evidence, bounded_passed=True)
    print(json.dumps(out, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
