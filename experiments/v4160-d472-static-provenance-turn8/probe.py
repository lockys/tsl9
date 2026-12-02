#!/usr/bin/env python3
"""Offline, bounded raw RV32 bit-pattern analysis; never executes target code."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, SIZE, ADDRESS, LEAF = 0x8000, 76800, 0x2000bf62, 0xd472
SOURCES = {
 'src/native/receive/state_leaf_reads.c': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 'src/native/receive/state_events.c': 'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf',
 'src/native/receive/ota_dispatch_146ac.inc': '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466',
}
WINDOWS = {0xd406:'0347650083475500ba97858317f7ff1f035707b56306f70417f7ff1f2312f7b46f609002',
 0xd468:'17f5ff1f035585af828017f5ff1f035505af8280',
 0x13a54:'ef90ffa1', 0x146c2:'ef801fdb'}

def require(ok, message):
    if not ok: raise ValueError(message)

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value

def read(data, pc, count, base=BASE):
    offset = pc - base
    require(count >= 0 and offset >= 0 and offset + count <= len(data), 'mapping: address outside image')
    return data[offset:offset+count]

def pair(data, pc, base=BASE):
    raw = read(data, pc, 8, base)
    u, w = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
    reg, op = (u >> 7) & 31, w & 127
    require(u & 127 == 0x17, 'pair: auipc opcode')
    require(reg != 0 and (w >> 15) & 31 == reg, 'pair: base register')
    require(op in (3, 35, 19, 103), 'pair: consumer opcode')
    if op == 35: imm = ((w >> 25) << 5) | ((w >> 7) & 31)
    else: imm = w >> 20
    return op, (w >> 12) & 7, reg, (w >> 7) & 31, (w >> 20) & 31, (pc + signed(u & 0xfffff000, 32) + signed(imm, 12)) & 0xffffffff

def lui_halfword(data, pc, base=BASE):
    raw = read(data, pc, 8, base)
    u, w = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
    reg, op, funct = (u >> 7) & 31, w & 127, (w >> 12) & 7
    require(u & 127 == 0x37, 'lui pair: opcode')
    require(reg != 0 and (w >> 15) & 31 == reg, 'lui pair: base register')
    require((op, funct) in ((3, 5), (35, 1)), 'lui pair: consumer')
    imm = ((w >> 25) << 5) | ((w >> 7) & 31) if op == 35 else w >> 20
    return op, funct, reg, (w >> 7) & 31, (w >> 20) & 31, (signed(u & 0xfffff000, 32) + signed(imm, 12)) & 0xffffffff

def jal(data, pc, base=BASE):
    w = int.from_bytes(read(data, pc, 4, base), 'little')
    require(w & 127 == 0x6f, 'jal: opcode')
    imm = (w >> 31 << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
    return (w >> 7) & 31, (pc + signed(imm, 21)) & 0xffffffff

def analyze(data):
    for pc, expected in WINDOWS.items():
        require(read(data, pc, len(bytes.fromhex(expected))).hex() == expected, 'window: %#x' % pc)
    refs, lui_refs, calls, literals = [], [], [], []
    for off in range(0, len(data)-7, 2):
        pc = BASE + off
        try:
            x = pair(data, pc)
            if x[-1] == ADDRESS: refs.append([pc, *x[:-1]])
        except ValueError: pass
        try:
            x = lui_halfword(data, pc)
            if x[-1] == ADDRESS: lui_refs.append([pc, *x[:-1]])
        except ValueError: pass
    for off in range(0, len(data)-3, 2):
        pc = BASE + off
        try: rd, target = jal(data, pc)
        except ValueError: continue
        if target == LEAF: calls.append([pc, rd])
    for off in range(len(data)-3):
        if int.from_bytes(data[off:off+4], 'little') == ADDRESS: literals.append(BASE+off)
    require(refs == [[0xd412,3,5,14,14,16],[0xd41e,35,1,14,4,15],[0xd472,3,5,10,10,16]], 'scan: xrefs')
    require(lui_refs == [], 'scan: lui xrefs')
    require(calls == [[0x13a54,1],[0x146c2,1]], 'scan: callers')
    require(literals == [], 'scan: literal32')
    require(pair(data, 0xd468)[-1] == 0x2000bf60, 'target: d468')
    require(read(data, 0xd470, 2) == b'\x82\x80' and read(data, 0xd47a, 2) == b'\x82\x80', 'return: c.jr ra')
    return {'auipc_consumer': refs, 'lui_halfword': lui_refs, 'jal': calls, 'literal32': literals}

def main():
    data = BIN.read_bytes()
    require(len(data) == SIZE and hashlib.sha256(data).hexdigest() == SHA, 'identity: BIN')
    for name, digest in SOURCES.items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, 'identity: ' + name)
    print(json.dumps({'passed': False, 'bounded_scan_checks_passed': True,
                      'limitation': 'Static bounded scan does not prove runtime behavior or complete provenance.',
                      'mapping': [BASE, BASE+len(data)], 'scan': analyze(data)}, indent=2))

def cli():
    try:
        main()
    except (ValueError, OSError) as exc:
        print(json.dumps({'passed': False, 'bounded_scan_checks_passed': False, 'error': str(exc)}, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(cli())
