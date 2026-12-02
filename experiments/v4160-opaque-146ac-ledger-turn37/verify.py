#!/usr/bin/env python3
"""Bounded static instruction-field ledger; never executes the firmware."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/ota_dispatch_146ac.inc'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_SHA = '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466'
BASE = 0x8000
# pc, raw, mnemonic, rd, rs1, rs2, immediate; None means no operand.
EXPECTED = [
 (0x146ac,0x3ff57513,'andi',10,10,None,1023),
 (0x146b0,0x01251793,'slli',15,10,None,18),
 (0x146b4,0x4516,'c.lwsp',10,2,None,68),
 (0x146b6,0xf0040737,'lui',14,None,None,0xf0040000),
 (0x146ba,0x177d,'c.addi',14,14,None,-1),
 (0x146bc,0x8d79,'c.and',10,10,14,None),
 (0x146be,0x8d5d,'c.or',10,10,15,None),
 (0x146c0,0xc2aa,'c.swsp',None,2,10,68),
 (0x146c2,0xdb1f80ef,'jal',1,None,None,-0x7250),
]
FORMAL = ['andi a0, a0, 1023','slli a5, a0, 18','c.lwsp a0, 68(sp)',
 'lui a4, 0xf0040','c.addi a4, -1','c.and a0, a4','c.or a0, a5',
 'c.swsp a0, 68(sp)','jal ra, tsl9_dispatch21_leaf_d472']

def need(ok, message):
    if not ok: raise ValueError(message)

def sx(v, n):
    return v - (1 << n) if v & (1 << (n - 1)) else v

def decode(pc, raw, size):
    if size == 4:
        op = raw & 127
        rd, rs, f = (raw >> 7) & 31, (raw >> 15) & 31, (raw >> 12) & 7
        if op == 0x13 and f == 7: return (pc,raw,'andi',rd,rs,None,sx(raw >> 20,12))
        if op == 0x13 and f == 1 and raw >> 25 == 0: return (pc,raw,'slli',rd,rs,None,(raw >> 20) & 31)
        if op == 0x37: return (pc,raw,'lui',rd,None,None,raw & 0xfffff000)
        if op == 0x6f:
            imm = ((raw >> 31) << 20) | (((raw >> 12) & 255) << 12) | (((raw >> 20) & 1) << 11) | (((raw >> 21) & 1023) << 1)
            return (pc,raw,'jal',rd,None,None,sx(imm,21))
    else:
        q, f = raw & 3, raw >> 13
        rd = (raw >> 7) & 31
        if q == 2 and f == 2 and rd:
            imm = ((raw >> 12 & 1) << 5) | ((raw >> 4 & 7) << 2) | ((raw >> 2 & 3) << 6)
            return (pc,raw,'c.lwsp',rd,2,None,imm)
        if q == 2 and f == 6:
            imm = ((raw >> 9 & 15) << 2) | ((raw >> 7 & 3) << 6)
            return (pc,raw,'c.swsp',None,2,(raw >> 2) & 31,imm)
        if q == 1 and f == 0 and rd:
            imm = ((raw >> 12 & 1) << 5) | ((raw >> 2) & 31)
            return (pc,raw,'c.addi',rd,rd,None,sx(imm,6))
        if q == 1 and f == 4 and raw >> 10 & 7 == 3 and not (raw >> 12 & 1):
            sub = (raw >> 5) & 3
            if sub in (2,3):
                r = 8 + (raw >> 7 & 7)
                return (pc,raw,'c.or' if sub == 2 else 'c.and',r,r,8 + (raw >> 2 & 7),None)
    raise ValueError('decode: unsupported opcode at %#x' % pc)

def ledger(window):
    out = []
    off = 0
    while off < len(window):
        need(off + 2 <= len(window), 'decode: truncated halfword')
        half = int.from_bytes(window[off:off+2], 'little')
        size = 4 if half & 3 == 3 else 2
        need(off + size <= len(window), 'decode: truncated instruction')
        out.append(decode(0x146ac + off, int.from_bytes(window[off:off+size], 'little'), size))
        off += size
    return out

def check_window(window):
    got = ledger(window)
    need(len(got) == len(EXPECTED), 'ledger: instruction count')
    for actual, expected in zip(got, EXPECTED):
        need(actual == expected, 'ledger: fields at %#x' % expected[0])
    need(got[-1][0] + got[-1][-1] == 0xd472, 'ledger: JAL target')

def snapshot(path, digest, size=None):
    data = path.read_bytes()
    need((size is None or len(data) == size) and hashlib.sha256(data).hexdigest() == digest, 'snapshot: ' + path.name)
    return data

def check_source(data):
    lines = re.findall(r'^\s*"([^"\\]+)\\n"', data.decode('utf-8'), re.M)
    start = lines.index('.Ldispatch21:') + 1
    need(lines[start:start+len(FORMAL)] == FORMAL, 'source: instruction sequence')

def negatives(window):
    # Each mutation changes exactly one encoded field or opcode bit, in memory only.
    for offset, bit, error in [(0,0,'decode:'),(1,4,'decode:'),(2,4,'ledger:'),
                               (4,7,'ledger:'),(8,7,'ledger:'),(14,2,'ledger:'),
                               (16,2,'ledger:'),(18,2,'ledger:'),(20,7,'ledger:'),
                               (22,7,'ledger:'),(24,4,'ledger:')]:
        changed = bytearray(window); changed[offset] ^= 1 << bit
        try: check_window(changed)
        except ValueError as exc:
            need(str(exc).startswith(error), 'mutation: unexpected error %s' % exc)
        else: raise ValueError('mutation: accepted offset %d bit %d' % (offset,bit))
    for path in (BIN, SOURCE):
        try: snapshot(path, '0' * 64)
        except ValueError as exc: need(str(exc) == 'snapshot: ' + path.name, 'negative: snapshot error')
        else: raise ValueError('negative: snapshot accepted')
    try: check_window(window[:-1])
    except ValueError as exc: need(str(exc).startswith('decode: truncated'), 'negative: truncation error')
    else: raise ValueError('negative: truncation accepted')

def main():
    inputs = ((BIN, BIN_SHA, 76800), (SOURCE, SOURCE_SHA, None))
    before = [None] * len(inputs)
    failed = False
    try:
        for i, args in enumerate(inputs):
            try:
                before[i] = snapshot(*args)
            except Exception:
                failed = True
        if not failed:
            check_source(before[1])
            window = before[0][0x146ac-BASE:0x146c6-BASE]
            check_window(window); negatives(window)
    except Exception:
        failed = True
    finally:
        for i, args in enumerate(inputs):
            try:
                after = snapshot(*args)
                if before[i] is None or after != before[i]:
                    failed = True
            except Exception:
                failed = True
    if failed:
        print(json.dumps({'passed': False, 'static_checks_passed': False,
                          'error': 'static verification failed'}))
        return
    print(json.dumps({'passed': False, 'static_checks_passed': True,
        'scope': '[0x146ac,0x146c2) plus JAL at 0x146c2',
        'live_in': ['a0','sp','32-bit [sp+68]'], 'assigned': ['a0','a4','a5','ra'],
        'memory': ['load 32-bit [sp+68] at 0x146b4','store 32-bit [sp+68] at 0x146c0'],
        'jal_target': '0xd472', 'limitation': 'static fields only; no execution or runtime claims'}, indent=2))

def cli():
    try: main()
    except Exception:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'error': 'static verification failed'}))
    return 1

if __name__ == '__main__': sys.exit(cli())
