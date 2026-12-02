"""Offline APP layout and control-flow check. No device or page contents needed."""
from pathlib import Path
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

def need(x, label):
    if not x:
        raise ValueError(label)

def sx(v, n):
    return v - (1 << n) if v >> (n-1) else v

def check(b):
    def u(pc,n=4):
        return int.from_bytes(b[pc-0x8000:pc-0x8000+n], 'little')
    def address(pc, op, f3, rd, rs):
        hi,lo=u(pc),u(pc+4)
        need(hi&4095 == (rs<<7)|0x17 and lo&0xfffff == (rs<<15)|(f3<<12)|(rd<<7)|op, 'pointer pair')
        return (pc+(hi&0xfffff000)+sx(lo>>20,12))&0xffffffff
    def jal(pc,rd,dst):
        w=u(pc)
        imm=(w>>31<<20)|((w>>12&255)<<12)|((w>>20&1)<<11)|((w>>21&1023)<<1)
        need(w&4095 == rd<<7|0x6f and pc+sx(imm,21)==dst,'jump')
    D=address(0x12e90,0x13,0,8,8)
    need(D==0x2000c494 and address(0x13224,3,4,14,14)==D+255 and address(0x12e66,0x13,0,11,11)==D,'second buffer')
    need(u(0x1322c)==0x05a00793 and u(0x13230)==0x00f70463,'marker gate')
    jal(0x13234,1,0x12e86); jal(0x12ee2,0,0x12e54); jal(0x12e7a,1,0x9c0a)
    need(u(0x12e9c)==u(0x12e62)==0x10000613,'copy/fill length')
    w=u(0x12ea8); need((w&0x01fff07f)==0x00f40023 and ((w>>25)<<5|(w>>7&31))==255 and u(0x12ea4)==0x05a00793,'marker store')
    offsets=[]
    for pc in (0x12eb4,0x12ebe,0x12ec8,0x12ed0,0x12eda):
        h=u(pc,2); need(h&0xe39f==0xc01c,'C.SW a5,...(s0)')
        offsets.append((h>>10&7)<<3|(h>>6&1)<<2|(h>>5&1)<<6)
    need(offsets==[0,4,8,12,16],'field offsets')
    E=address(0x1324a,0x13,0,10,10)
    need(E==0x2000c30c and address(0x13254,3,4,14,14)==E+255,'next buffer')

if __name__=='__main__':
    data=BIN.read_bytes(); need(sha256(data).hexdigest()==DIGEST,'APP identity'); check(data)
    for pc,mask in ((0x13230,0x1000),(0x12ee2,0x80),(0x12e9c,0x100000),(0x12ea8,0x80),(0x12ed0,0x40),(0x13258,0x100000)):
        bad=bytearray(data); k=pc-0x8000
        bad[k:k+4]=(int.from_bytes(bad[k:k+4],'little')^mask).to_bytes(4,'little')
        try: check(bad)
        except ValueError: continue
        raise ValueError(f'accepted mutation at {pc:x}')
    print('PASS: original APP; two distinct page buffers, marker, five word stores, three jumps; six mutations rejected')
