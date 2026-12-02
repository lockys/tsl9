#!/usr/bin/env python3
"""Static original-byte checks; no firmware execution or complete disassembly."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EVIDENCE = ROOT / 'analysis/action-dispatch-2026-10-24/evidence.json'
BASE, START, END = 0x8000, 0x10dcc, 0x10e82

def signed(v, n):
    return v - (1 << n) if v & (1 << (n - 1)) else v

def main():
    image = IMAGE.read_bytes()
    assert hashlib.sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    span = image[START-BASE:END-BASE]
    assert len(span) == 182 and hashlib.sha256(span).hexdigest() == '52369fcdb54dd4df63829d1d2d746e08ffe8f3556a04e361175ad9612e99fdfd'
    ops = next(f for f in json.loads(EVIDENCE.read_text(encoding='utf8'))['selected_functions'] if f['name'] == 'tsl9_registered_callbacks_provider_10dcc')['operations']
    assert len(ops) == 65
    pc = START
    for op in ops:
        raw = bytes.fromhex(op['bytes'])
        assert op['addr'] == pc and len(raw) == op['size'] == (4 if raw[0] & 3 == 3 else 2)
        assert image[pc-BASE:pc-BASE+len(raw)] == raw
        pc += len(raw)
    assert pc == END
    def word(addr, n=4): return int.from_bytes(image[addr-BASE:addr-BASE+n], 'little')
    # Decode the full set of direct conditional branches, compressed jump, and JAL.
    expected = {0x10ddc:0x10e6c, 0x10df4:0x10e6c, 0x10df8:0x10de8,
                0x10e08:0x10d9a, 0x10e0e:0x10e3c, 0x10e32:0x10e4a,
                0x10e38:0x10e20, 0x10e80:0x10e6a}
    found = {}
    for op in ops:
        p, n = op['addr'], op['size']
        x = word(p, n)
        if n == 4 and x & 127 == 0x63:
            imm = ((x>>31)&1)<<12 | ((x>>7)&1)<<11 | ((x>>25)&63)<<5 | ((x>>8)&15)<<1
            found[p] = p + signed(imm, 13)
        elif n == 4 and x & 127 == 0x6f:
            imm = ((x>>31)&1)<<20 | ((x>>12)&255)<<12 | ((x>>20)&1)<<11 | ((x>>21)&1023)<<1
            assert (x>>7)&31 == 1
            found[p] = p + signed(imm, 21)
        elif n == 2 and x & 3 == 1 and (x>>13) in (6,7):
            imm = ((x>>12)&1)<<8 | ((x>>10)&3)<<3 | ((x>>5)&3)<<6 | ((x>>3)&3)<<1 | ((x>>2)&1)<<5
            found[p] = p + signed(imm, 9)
        elif n == 2 and x & 3 == 1 and x>>13 == 5:
            imm = ((x>>12)&1)<<11 | ((x>>11)&1)<<4 | ((x>>9)&3)<<8 | ((x>>8)&1)<<10 | ((x>>7)&1)<<6 | ((x>>6)&1)<<7 | ((x>>3)&7)<<1 | ((x>>2)&1)<<5
            found[p] = p + signed(imm, 12)
    assert found == expected, found
    # Independently decode PC-relative byte load/store pairs, including registers.
    for p, target, store in ((0x10dcc,0x2000bfe1,True),(0x10dd4,0x2000bfe0,False),(0x10e5c,0x2000bfd4,False),(0x10e78,0x2000bfd4,False)):
        a, b = word(p), word(p+4)
        assert a & 127 == 0x17 and (b>>15)&31 == (a>>7)&31
        if store:
            assert b & 127 == 0x23 and (b>>12)&7 == 0 and (b>>20)&31 == 0
            imm = ((b>>25)<<5) | ((b>>7)&31)
        else:
            assert b & 127 == 0x03 and (b>>12)&7 == 4
            imm = b>>20
        assert (p + signed(a & 0xfffff000, 32) + signed(imm, 12)) & 0xffffffff == target
    print('OK: image, 182 bytes, 65 listing entries, 8 direct edges, 4 PC-relative byte addresses')

if __name__ == '__main__': main()
