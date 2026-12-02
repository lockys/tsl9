"""Pinned, bounded static decode of the APP reset-memory prefix; no execution."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
PREFIX = bytes.fromhex('97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe138501089745ff1f938565276377b500232005001105e36db5fe')


def inspect(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    def word(pc):
        return int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    def pair(pc, reg):
        hi, lo = word(pc), word(pc+4)
        if hi & 0xfff != (reg << 7 | 0x17) or lo & 0xfffff != (reg << 15 | reg << 7 | 0x13):
            raise ValueError('unexpected AUIPC/ADDI operands')
        i = lo >> 20
        return (pc + (hi & 0xfffff000) + i - (4096 if i & 2048 else 0)) & 0xffffffff
    w = word(BASE)
    if w & 0xfff != 0x6f:
        raise ValueError('entry is not JAL x0')
    imm = ((w >> 31) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
    entry = BASE + imm - (0x200000 if imm & 0x100000 else 0)
    if entry != 0x186aa or data[entry-BASE:entry-BASE+len(PREFIX)] != PREFIX:
        raise ValueError('reset prefix mismatch')
    gp, sp, src, end = pair(0x186aa, 3), pair(0x186b2, 2), pair(0x186ba, 10), pair(0x186e2, 11)
    if (gp, sp, src, end) != (0x20004000, 0x20010000, 0x1ab60, 0x2000c958):
        raise ValueError('unexpected computed address')
    return {'entry': entry, 'gp': gp, 'sp': sp, 'copy_src': (src, src+128),
            'copy_dst': (gp, gp+128), 'zero_dst': (gp+128, end)}


if __name__ == '__main__':
    print(inspect(BIN.read_bytes()))
