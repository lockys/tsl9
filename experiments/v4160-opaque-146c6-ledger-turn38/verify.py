#!/usr/bin/env python3
"""Static RV32 field ledger, not an emulator. Run with Python -B (also -O).

The interval is conditional on the preceding call returning; no reachability or
runtime memory claims are made. Pins establish local identity, not authenticity.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_146ac.inc'
PINS = ((BIN, 76800, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
        (SOURCE, 999, '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466'))
BASE, START, END = 0x8000, 0x146c6, 0x146e8

# Manual transcription, independent of the decoder. Memory signedness means
# sign-extension on load; stores have no signedness.
# pc, raw, length, op, rd, rs1, rs2, imm, target, memory
EXPECTED = (
 (0x146c6,0x4796,2,'c.lwsp',15,2,None,68,None,('load',32,'signed')),
 (0x146c8,0x01e51713,4,'slli',14,10,None,30,None,None),
 (0x146cc,0x8109,2,'c.srli',10,10,None,2,None,None),
 (0x146ce,0x078a,2,'c.slli',15,15,None,2,None,None),
 (0x146d0,0x8389,2,'c.srli',15,15,None,2,None,None),
 (0x146d2,0x8fd9,2,'c.or',15,15,14,None,None,None),
 (0x146d4,0xc2be,2,'c.swsp',None,2,15,68,None,('store',32,None)),
 (0x146d6,0x47a6,2,'c.lwsp',15,2,None,72,None,('load',32,'signed')),
 (0x146d8,0x07f57513,4,'andi',10,10,None,127,None,None),
 (0x146dc,0xf807f793,4,'andi',15,15,None,-128,None,None),
 (0x146e0,0x8d5d,2,'c.or',10,10,15,None,None,None),
 (0x146e2,0xc4aa,2,'c.swsp',None,2,10,72,None,('store',32,None)),
 (0x146e4,0xc3ff80ef,4,'jal',1,None,None,-29634,0xd322,None),
)

class DecodeError(ValueError): pass

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(data, pc, base=BASE):
    pos = pc - base
    if pc & 1 or pos < 0 or pos + 2 > len(data):
        raise DecodeError('alignment or truncated halfword')
    h = int.from_bytes(data[pos:pos+2], 'little')
    size = 4 if h & 3 == 3 else 2
    if size == 4 and h & 0x1f == 0x1f:
        raise DecodeError('long encoding')
    if pos + size > len(data):
        raise DecodeError('truncated instruction')
    w = int.from_bytes(data[pos:pos+size], 'little')
    op = rd = rs1 = rs2 = imm = target = mem = None
    if size == 4:
        opcode, f = w & 127, (w >> 12) & 7
        rd, rs1 = (w >> 7) & 31, (w >> 15) & 31
        if opcode == 0x13 and f == 1 and w >> 25 == 0:
            op, imm = 'slli', (w >> 20) & 31
        elif opcode == 0x13 and f == 7:
            op, imm = 'andi', signed(w >> 20, 12)
        elif opcode == 0x6f:
            op, rs1 = 'jal', None
            imm = signed(((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1), 21)
            target = pc + imm
    else:
        q, f = w & 3, w >> 13
        r = (w >> 7) & 31
        if q == 2 and f == 2 and r:
            op, rd, rs1 = 'c.lwsp', r, 2
            imm = ((w >> 12 & 1) << 5) | ((w >> 4 & 7) << 2) | ((w >> 2 & 3) << 6)
            mem = ('load', 32, 'signed')
        elif q == 2 and f == 6:
            op, rs1, rs2 = 'c.swsp', 2, (w >> 2) & 31
            imm = ((w >> 9 & 15) << 2) | ((w >> 7 & 3) << 6)
            mem = ('store', 32, None)
        elif q == 2 and f == 0 and r and not (w & 0x1000):
            op, rd, rs1, imm = 'c.slli', r, r, (w >> 2) & 31
        elif q == 1 and f == 4 and (w >> 10 & 3) == 0 and not (w & 0x1000):
            rd = rs1 = 8 + (w >> 7 & 7)
            op, imm = 'c.srli', (w >> 2) & 31
        elif q == 1 and f == 4 and (w >> 10 & 7) == 3 and (w >> 5 & 3) == 2:
            rd = rs1 = 8 + (w >> 7 & 7)
            rs2, op = 8 + (w >> 2 & 7), 'c.or'
    if op is None:
        raise DecodeError('unsupported encoding')
    return (pc,w,size,op,rd,rs1,rs2,imm,target,mem)

def walk(data, start=START, end=END, base=BASE, limit=64):
    if start > end or limit < 0:
        raise DecodeError('invalid bounds')
    rows, pc = [], start
    while pc < end:
        if len(rows) >= limit:
            raise DecodeError('instruction limit')
        row = decode(data[:end-base], pc, base)
        if pc + row[2] > end:
            raise DecodeError('crosses end')
        rows.append(row)
        pc += row[2]
        if row[3] == 'jal' and pc != end:
            raise DecodeError('early control transfer')
    return tuple(rows)

def snapshot(spec):
    path, size, digest = spec
    b = path.read_bytes()
    if len(b) != size or hashlib.sha256(b).hexdigest() != digest:
        raise ValueError('pin mismatch')
    return b

def main():
    before = [None, None]
    failed = False
    rows = None
    try:
        for i, spec in enumerate(PINS):
            try: before[i] = snapshot(spec)
            except Exception: failed = True
        if not failed:
            rows = walk(before[0])
            if rows != EXPECTED: raise ValueError('ledger mismatch')
    except Exception:
        failed = True
    finally:
        for i, spec in enumerate(PINS):
            try:
                after = snapshot(spec)
                if before[i] is None or before[i] != after: failed = True
            except Exception: failed = True
    result = {'passed': False, 'bounded_passed': not failed}
    if not failed:
        result.update(scope='[0x146c6,0x146e8)', fields=['pc','raw','length','op','rd','rs1','rs2','imm','target','memory'], rows=rows,
                      limitation='static fields only; conditional successor, no execution or reachability')
    else: result['error'] = 'static verification failed'
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__': sys.exit(main())
