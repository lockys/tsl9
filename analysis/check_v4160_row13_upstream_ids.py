"""Check two selected dispatcher paths in the v4.1.60 image, not execution."""
from hashlib import sha256
from pathlib import Path
b = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
def require(ok, msg):
    if not ok: raise ValueError(msg)
def word(p): return int.from_bytes(b[p-0x8000:p-0x8000+4], 'little')
def sx(x, n): return (x ^ (1 << (n-1))) - (1 << (n-1))
def branch(p):
    w=word(p); require((w & 0x707f)==0x63, f'not beq {p:x}')
    d=((w>>31)<<12)|(((w>>7)&1)<<11)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)
    return p+sx(d,13)
def jump(p):
    w=word(p); require((w&0xfff)==0x6f, f'not tail JAL {p:x}')
    d=((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
    return p+sx(d,21)
def pin(p, h):
    z=bytes.fromhex(h); require(b[p-0x8000:p-0x8000+len(z)]==z, f'bytes {p:x}')
require(sha256(b).hexdigest()=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'image hash')
pin(0x14d5e,'83570400'); pin(0x14d7a,'13075014'); pin(0x14f62,'1307d039')
pin(0x14f6a,'22852244b2404101'); pin(0x150a6,'22852244b2404101')
require(branch(0x14d7e)==0x150a6,'ID 325 branch')
# The 925 path is a BNE to the dispatcher return, so pin the branch bytes.
pin(0x14f66,'e39ee7e2')
require(jump(0x14f72)==0xd64a and jump(0x150ae)==0xd632,'target')
print('PASS: image hash, two ID compare windows, ID 325 branch and both tail-jump targets')
