#!/usr/bin/env python3
"""Pinned, bounded byte/field checks; not an instruction interpreter."""
import hashlib
import json
import sys
from pathlib import Path

BASE = 0x8000
IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0xa7d2: bytes.fromhex('9386f4ff1307f4ff171600200346a66f854793f6f60f1377f70f6307f61231ce89456301b616a2852244b24002492685924441016fd0601fef50a055e31225fd9717002083c7a76c91c30945a38aa10a45bf9717002083c7876bddd38947a38af10a79bf9717002083c7676ad1fb0145a38a010aef50805161b763fdd7049716002083c6566863fee706d1de89ca894763f0d7028d471305f005638af60297170020a382076697170020238c0764a5bf'),
    0xa8a0: bytes.fromhex('efb07070f1b7'),
}

def need(ok, what):
    if not ok:
        raise ValueError(what)

def sx(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def branch(w, pc):
    need(w & 127 == 0x63, 'branch opcode')
    imm = (w >> 31 << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
    return (w >> 12 & 7, w >> 15 & 31, w >> 20 & 31, pc + sx(imm, 13))

def cb(h, pc):
    need(h & 3 == 1 and h >> 13 in (6, 7), 'compressed branch opcode')
    imm = ((h >> 12 & 1) << 8) | ((h >> 10 & 3) << 3) | ((h >> 5 & 3) << 6) | ((h >> 3 & 3) << 1) | ((h >> 2 & 1) << 5)
    return (h >> 13, 8 + (h >> 7 & 7), pc + sx(imm, 9))

def cj(h, pc):
    need(h & 3 == 1 and h >> 13 == 5, 'compressed jump opcode')
    imm = ((h >> 12 & 1) << 11) | ((h >> 11 & 1) << 4) | ((h >> 9 & 3) << 8) | ((h >> 8 & 1) << 10) | ((h >> 7 & 1) << 6) | ((h >> 6 & 1) << 7) | ((h >> 3 & 7) << 1) | ((h >> 2 & 1) << 5)
    return pc + sx(imm, 12)

def jal(w, pc):
    need(w & 127 == 0x6f, 'jal opcode')
    imm = (w >> 31 << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
    return (w >> 7 & 31, pc + sx(imm, 21))

def pair(hi, lo, pc, store, reg):
    need((hi & 127, hi >> 7 & 31) == (0x17, reg), 'auipc fields')
    need((lo & 127, lo >> 12 & 7, lo >> 15 & 31) == (0x23 if store else 3, 0 if store else 4, reg), 'memory fields')
    if store:
        need(lo >> 20 & 31 == 0, 'store source')
        imm = sx((lo >> 25 << 5) | (lo >> 7 & 31), 12)
    else:
        need(lo >> 7 & 31 == reg, 'load destination')
        imm = sx(lo >> 20, 12)
    return (pc + sx(hi & 0xfffff000, 32) + imm) & 0xffffffff

def decode(data, identity=True):
    need(len(data) == 76800, 'size')
    if identity:
        need(hashlib.sha256(data).hexdigest() == SHA, 'sha256')
    for pc, raw in WINDOWS.items():
        need(data[pc-BASE:pc-BASE+len(raw)] == raw, 'window %#x' % pc)
    def word(pc, n=4): return int.from_bytes(data[pc-BASE:pc-BASE+n], 'little')
    branches = {0xa7ec:(0,12,15,0xa91a), 0xa84c:(7,15,13,0xa8a6), 0xa858:(7,15,14,0xa8d4), 0xa862:(7,15,13,0xa882), 0xa86c:(0,13,15,0xa8a0)}
    for pc, fields in branches.items(): need(branch(word(pc),pc) == fields, 'branch fields %#x' % pc)
    for pc, fields in {0xa7f0:(6,12,0xa84c), 0xa85c:(6,13,0xa7f8), 0xa85e:(6,13,0xa870)}.items():
        need(cb(word(pc,2),pc) == fields, 'compressed branch fields %#x' % pc)
    need(jal(word(0xa8a0), 0xa8a0) == (1, 0x167a6), 'call fields')
    need(cj(word(0xa8a4,2), 0xa8a4) == 0xa870, 'jump fields')
    need(pair(word(0xa7da),word(0xa7de),0xa7da,False,12) == 0x2000bed4, 'first byte address')
    need(pair(word(0xa850),word(0xa854),0xa850,False,13) == 0x2000bed5, 'loaded byte address')
    need(pair(word(0xa870),word(0xa874),0xa870,True,15) == 0x2000bed5, 'store byte address')
    return {'path':'a7d2 -> a84c -> a850 -> a85c -> a85e -> a862 -> a866 -> a86c -> a8a0 -> a8a4 -> a870 -> a874', 'conditions':'byte[0x2000bed4]=0; ((s1-1)&255)>1; ((s0-1)&255)>1; byte[0x2000bed5]=3 at load; call at a8a0 returns to a8a4', 'store':'byte[0x2000bed5]=0', 'scope':'conditional local path, not reachability or complete predecessor inventory'}

if __name__ == '__main__':
    try:
        need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, 'use -I -S -B')
        need(len(sys.argv) == 1, 'no arguments')
        print(json.dumps(decode(IMAGE.read_bytes()), sort_keys=True))
    except (ValueError, OSError) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        sys.exit(1)
