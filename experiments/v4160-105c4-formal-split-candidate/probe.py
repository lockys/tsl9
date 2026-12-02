#!/usr/bin/env python3
"""Bounded offline observations only; deliberately not an integration proof."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'src/native/receive/feature_state_records.c'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE_SHA = '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
NAME = b'tsl9_feature_state_records_provider_105c4'

def need(v, message):
    if not v:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def check_source(b):
    need(sha(b) == SOURCE_SHA, 'source pin mismatch')
    need(b.count(NAME) == 3, 'definition and two address references required')

def signed(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x

def read(b, pc, size):
    offset = pc - 0x8000
    need(offset >= 0 and offset + size <= len(b), 'BIN bounds')
    return int.from_bytes(b[offset:offset+size], 'little')

def pcrel(b, pc, reg):
    u, i = read(b, pc, 4), read(b, pc+4, 4)
    need(u & 0x7f == 0x17 and (u >> 7) & 31 == reg, 'AUIPC')
    need(i & 0x707f == 0x13 and (i >> 7) & 31 == reg and (i >> 15) & 31 == reg, 'ADDI')
    return (pc + signed(u & 0xfffff000, 32) + signed(i >> 20, 12)) & 0xffffffff

def jal(b, pc):
    w = read(b, pc, 4)
    need(w & 127 == 0x6f, 'JAL')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    return pc + signed(imm, 21), (w >> 7) & 31

def cj(b, pc):
    w = read(b, pc, 2)
    need(w & 0xe003 == 0xa001, 'C.J')
    imm = (((w>>12)&1)<<11)|(((w>>11)&1)<<4)|(((w>>9)&3)<<8)|(((w>>8)&1)<<10)|(((w>>7)&1)<<6)|(((w>>6)&1)<<7)|(((w>>3)&7)<<1)|(((w>>2)&1)<<5)
    return pc + signed(imm, 12)

def cb(b, pc):
    w = read(b, pc, 2)
    need(w & 0xe003 == 0xc001, 'C.BEQZ')
    imm = (((w>>12)&1)<<8)|(((w>>10)&3)<<3)|(((w>>5)&3)<<6)|(((w>>3)&3)<<1)|(((w>>2)&1)<<5)
    return pc + signed(imm, 9), 8 + ((w >> 7) & 7)

def run():
    src, b = SOURCE.read_bytes(), BIN.read_bytes()
    check_source(src)
    need(sha(b) == BIN_SHA, 'reference BIN pin mismatch')
    need(b[0x105c4-0x8000:0x105d0-0x8000].hex() == '034535007115133515008280', 'leaf bytes')
    addresses = {'1094c': pcrel(b, 0x1094c, 10), '10be4': pcrel(b, 0x10be4, 13), '10956': jal(b, 0x10956), '1095a': cb(b, 0x1095a), '10bf6': cj(b, 0x10bf6), '10bbe': jal(b, 0x10bbe)}
    need(addresses == {'1094c': 0x105c4, '10be4': 0x105c4, '10956': (0x1083c, 1), '1095a': (0x109bc, 10), '10bf6': 0x10bbe, '10bbe': (0x107c6, 0)}, 'decoded targets')
    need(read(b, 0x107d6, 2) == 0x9682, 'indirect call bytes')
    mutations = {'anchor': src.replace(b'Original0x105C4', b'Original0x105C5', 1), 'duplicate caller': src + NAME, 'alias': src + b'\n#define alias ' + NAME + b'\n'}
    for label, mutant in mutations.items():
        need(mutant != src, label + ' mutation did not apply')
        try:
            check_source(mutant)
        except ValueError as exc:
            need(str(exc) == 'source pin mismatch', label + ' unexpected rejection')
        else:
            raise ValueError(label + ' accepted')
    return addresses

if __name__ == '__main__':
    try:
        facts = run()
        print(json.dumps({'passed': False, 'static_checks_passed': True, 'decoded': facts, 'gap': 'formal split and full integration not proved'}, sort_keys=True))
    except (OSError, ValueError) as exc:
        print(json.dumps({'passed': False, 'static_checks_passed': False, 'error': str(exc)}, sort_keys=True))
    sys.exit(1)
