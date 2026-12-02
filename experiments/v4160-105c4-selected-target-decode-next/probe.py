#!/usr/bin/env python3
"""Decode selected instruction immediates from the pinned v4.1.60 image."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000

def need(ok, message):
    if not ok:
        raise ValueError(message)

def signed(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x

def decode_pair(pc, data):
    hi = int.from_bytes(data[:4], 'little')
    lo = int.from_bytes(data[4:8], 'little')
    need(len(data) == 8 and hi & 0x7f == 0x17 and lo & 0x707f == 0x13, 'AUIPC/ADDI opcodes')
    need((hi >> 7) & 31 == (lo >> 15) & 31 and (hi >> 7) & 31 == (lo >> 7) & 31, 'pair registers')
    return (pc + signed(hi & 0xfffff000, 32) + signed(lo >> 20, 12)) & 0xffffffff

def decode_jump(pc, data, kind):
    n = int.from_bytes(data, 'little')
    if kind == 'jal':
        need(len(data) == 4 and n & 0x7f == 0x6f, 'JAL opcode')
        imm = ((n >> 31) & 1) << 20 | ((n >> 21) & 0x3ff) << 1 | ((n >> 20) & 1) << 11 | ((n >> 12) & 0xff) << 12
        bits = 21
    elif kind == 'cj':
        need(len(data) == 2 and n & 0xe003 == 0xa001, 'C.J opcode')
        imm = ((n >> 12) & 1) << 11 | ((n >> 11) & 1) << 4 | ((n >> 9) & 3) << 8 | ((n >> 8) & 1) << 10 | ((n >> 7) & 1) << 6 | ((n >> 6) & 1) << 7 | ((n >> 3) & 7) << 1 | ((n >> 2) & 1) << 5
        bits = 12
    elif kind == 'cb':
        need(len(data) == 2 and n & 0xe003 in (0xc001, 0xe001), 'C.BEQZ/C.BNEZ opcode')
        imm = ((n >> 12) & 1) << 8 | ((n >> 10) & 3) << 3 | ((n >> 5) & 3) << 6 | ((n >> 3) & 3) << 1 | ((n >> 2) & 1) << 5
        bits = 9
    else:
        raise ValueError('unsupported instruction kind')
    return (pc + signed(imm, bits)) & 0xffffffff

def main():
    image = IMAGE.read_bytes()
    need(len(image) == 76800 and hashlib.sha256(image).hexdigest() == PIN, 'image pin')
    try:
        decode_jump(0, b'\x01\xc0', 'unknown')
    except ValueError as exc:
        need(str(exc) == 'unsupported instruction kind', 'unknown kind rejection')
    else:
        raise ValueError('accepted unknown instruction kind')
    # Pair PCs are the HI relocation sites; LO relocations name those HI anchors.
    rows = [(0x1094c, 'pair', 0x105c4), (0x10be4, 'pair', 0x105c4),
            (0x10956, 'jal', 0x1083c), (0x10bbe, 'jal', 0x107c6),
            (0x10bf6, 'cj', 0x10bbe), (0x105d4, 'cb', 0x105e8),
            (0x105ea, 'cj', 0x105e4)]
    result = []
    for pc, kind, expected in rows:
        size = 8 if kind == 'pair' else 4 if kind == 'jal' else 2
        data = image[pc-BASE:pc-BASE+size]
        decode = decode_pair if kind == 'pair' else lambda p, d: decode_jump(p, d, kind)
        actual = decode(pc, data)
        need(actual == expected, 'target mismatch at '+hex(pc))
        changed = bytearray(data)
        # Flip an immediate bit without changing opcode or register fields.
        if kind == 'pair': changed[6] ^= 0x10
        elif kind == 'jal': changed[2] ^= 0x10
        else: changed[0] ^= 0x08
        need(decode(pc, changed) != expected, 'mutation accepted at '+hex(pc))
        result.append({'pc':hex(pc),'kind':kind,'bytes':data.hex(),'target':hex(actual)})
    print(json.dumps({'status':'SELECTED_ONLY','base_assumption':hex(BASE),'cases':result,'immediate_mutations_rejected':len(result)}, indent=2))

if __name__ == '__main__':
    main()
