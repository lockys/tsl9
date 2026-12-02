"""Verify the A2 caller's decisions. CLI: python check_v131_a2_after_return.py CARRIER.
Local control-flow projection with successful accesses, preserved frame and returning callees.
Not an allocator, queue, MMIO or device emulator.
"""
from hashlib import sha256
from pathlib import Path
import sys

def need(ok):
    if not ok: raise ValueError('A2 continuation mismatch')

def sext(x,n): return x-(1<<n) if x>>(n-1) else x

def bind(b):
    need(sha256(b).hexdigest()=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22')
    def u(pc,n):return int.from_bytes(b[pc-0x40000:pc-0x40000+n],'little')
    def branch(pc,a,c):
        w=u(pc,4);f=w>>12&7;need(w&127==99 and f in (0,1));imm=(w>>31<<12)|((w>>7&1)<<11)|((w>>25&63)<<5)|((w>>8&15)<<1)
        return pc+sext(imm,13) if (a!=c if f else a==c) else pc+4
    for pc,h in [(0x4664c,'a1aa'),(0x467a4,'e31505ec09a8'),(0x467ba,'9307f00fe308faeaa2855285efc03fa46db5'),(0x4666e,'2285efc0bfb4e24703c5c73a97a0fb1fe78020c12a8461b7'),(0x431d2,'09e9232694201545'),(0x431e4,'0347e5ff9307f00f6306f700232694201145d5b797d0fb1fe78080f1014523269420d1bf'),(0x4660c,'1de021653345a900')]:
        raw=bytes.fromhex(h);need(b[pc-0x40000:pc-0x40000+len(raw)]==raw)
    need(0x431f8+0x1ffbd000-232==0x20000110 and 0x4667a+0x1ffba000-1006==0x2000028c)
    def action(rc,s4,m,flag):
        pc=branch(0x467a4,rc,0)
        if pc==0x467a8: pc=branch(0x467be,s4,255)
        if pc==0x467c2:return ('forward',s4,m)
        need(pc==0x4666e)
        if not m:return ('null',5)
        if branch(0x431ec,flag,255)==0x431f8:return ('release-call',m)
        return ('flag-reject',4)
    return action

if __name__=='__main__':
    action=bind(Path(sys.argv[1]).read_bytes());m=0x21000028;n=0
    for rc in (0,1,2,0x100,0x80000000,0xffffffff):
        for s4 in range(256):
            for flag in (0,7,254,255):
                expected=('forward',s4,m) if rc==0 and s4!=255 else ('release-call',m) if flag==255 else ('flag-reject',4)
                need(action(rc,s4,m,flag)==expected);n+=1
    need(action(1,7,0,None)==('null',5));print(f'PASS: {n} A2 continuation cases + null helper control')
