"""Bounded raw encoding scan of one fixed APP; no target execution."""
import hashlib
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, END = 0x8000, 0x1ac00
TARGET = range(0x1ab46, 0x1ab48)

def signed(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x

def scan(data):
    assert len(data) == END - BASE
    # Every byte: literal pointers into either target byte, including unaligned data.
    pointers = [(BASE+i, int.from_bytes(data[i:i+4], 'little')) for i in range(len(data)-3)
                if int.from_bytes(data[i:i+4], 'little') in TARGET]
    pairs = []
    # Every halfword: adjacent 32-bit LUI/AUIPC + ADDI or scalar load, including data.
    for i in range(0, len(data)-7, 2):
        a = int.from_bytes(data[i:i+4], 'little')
        b = int.from_bytes(data[i+4:i+8], 'little')
        opc, rd = a & 127, (a >> 7) & 31
        if opc not in (0x17, 0x37) or not rd or (b >> 15) & 31 != rd:
            continue
        upper = signed(a & 0xfffff000, 32)
        origin = (BASE+i if opc == 0x17 else 0) + upper
        addr = (origin + signed(b >> 20, 12)) & 0xffffffff
        op, funct = b & 127, (b >> 12) & 7
        if op == 0x13 and funct == 0 and addr in TARGET:
            pairs.append((BASE+i, 'address', addr))
        if op == 0x03 and funct in (0, 1, 2, 4, 5):
            width = {0:1, 1:2, 2:4, 4:1, 5:2}[funct]
            if any(addr <= t < addr+width for t in TARGET):
                pairs.append((BASE+i, 'load', addr))
    # Adjacent 32-bit LW rd,36(gp) then load via rd; this only covers
    # the specific initialized pointer alias, not copies, control flow or RVC.
    aliases = []
    for i in range(0, len(data)-7, 2):
        a = int.from_bytes(data[i:i+4], 'little')
        b = int.from_bytes(data[i+4:i+8], 'little')
        rd = (a >> 7) & 31
        if (a & 127) != 3 or (a >> 12) & 7 != 2 or (a >> 15) & 31 != 3 or signed(a >> 20, 12) != 36 or not rd:
            continue
        if (b & 127) != 3 or (b >> 15) & 31 != rd:
            continue
        funct, off = (b >> 12) & 7, signed(b >> 20, 12)
        if funct in (0, 1, 2, 4, 5):
            width = {0:1, 1:2, 2:4, 4:1, 5:2}[funct]
            if off < 4 and off + width > 2:
                aliases.append((BASE+i, off, width))
    return pointers, pairs, aliases

def main():
    image = IMAGE.read_bytes()
    assert hashlib.sha256(image).hexdigest() == HASH
    assert image[0x1ab44-BASE:0x1ab48-BASE] == bytes.fromhex('f1ff0000')
    pointers, pairs, aliases = scan(image)
    assert pointers == [] and pairs == [] and aliases == []
    print('raw literal pointers:', [(hex(a),hex(v)) for a,v in pointers])
    print('adjacent address/load pairs:', [(hex(a),k,hex(v)) for a,k,v in pairs])
    print('adjacent GP+36 pointer/load aliases:', aliases)
    # Synthetic discoveries must work without relying on the image hash.
    modified = bytearray(image)
    modified[0:4] = (0x1ab46).to_bytes(4, 'little')
    assert (BASE, 0x1ab46) in scan(modified)[0]
    # lui x5,0x1b; lhu x6,-1210(x5) reads 1ab46
    modified = bytearray(image)
    modified[0:8] = (0x0001b2b7).to_bytes(4,'little') + (0xb462d303).to_bytes(4,'little')
    assert (BASE, 'load', 0x1ab46) in scan(modified)[1]
    modified[4:8] = (0xb442d303).to_bytes(4,'little') # halfword ends before target
    assert (BASE, 'load', 0x1ab44) not in scan(modified)[1]
    # lw x5,36(gp); lhu x6,2(x5)
    modified[0:8] = (0x0241a283).to_bytes(4,'little') + (0x0022d303).to_bytes(4,'little')
    assert (BASE, 2, 2) in scan(modified)[2]
    modified[4:8] = (0x0002d303).to_bytes(4,'little')
    assert (BASE, 0, 2) not in scan(modified)[2]
    print('PASS: fixed identity, bytes, synthetic pointer/load/alias and non-overlap mutations')

if __name__ == '__main__':
    main()
