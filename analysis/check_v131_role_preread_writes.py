"""V1.31 reference: write destinations after registration but before the first record read.

First role: 0x6d5b6..0x6d636, setter 0x4600e, two 16-byte fill requests.
Second role: 0x6aeb6..0x6aeea and helper 0x6ae4e. This is a union over
branches, not one execution: registration failure or the role gate can skip reads.
Assume nominal saved base registers, Xwchc, bounded fill and ordinary returns.
Does not cover earlier registration, stack/interrupts, or prove cfg+52 stays zero.
Run: python analysis/check_v131_role_preread_writes.py <V1.31 main segment>
"""
from hashlib import sha256
from pathlib import Path
import sys
from check_v131_descriptor_edges import edges


def need(ok):
    if not ok:
        raise ValueError('role pre-read write mismatch')


def check(b):
    need(sha256(b).hexdigest() == '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22')
    def window(p,n): return b[p-0x40000:p-0x40000+n]
    def word(p): return int.from_bytes(window(p,4),'little')
    base=0x20003000
    for p,rd in [(0x6d594,9),(0x6d5d8,9),(0x6d5f0,8),(0x6d61e,18),(0x6aeae,8)]:
        need(word(p)==base+(rd<<7)+0x37)
    # Decode S-immediates rather than comparing only the starting addresses.
    writes=[]
    for lo,hi in [(0x6d5b6,0x6d636),(0x4600e,0x46018),(0x6aeb6,0x6aeea),(0x6ae4e,0x6ae7c)]:
        pc=lo; a5base=None
        while pc<hi:
            w=word(pc); h=w&65535; n=4 if h&3==3 else 2
            if n==4 and w&127==55 and (w>>7&31)==15: a5base=w&0xfffff000
            if n==4 and w&127==35:
                rs=w>>15&31; f=w>>12&7; off=(w>>25<<5)|(w>>7&31)
                need(rs in (9,15,18) and f in (0,2))
                regbase=a5base if rs==15 else base; need(regbase==base)
                writes.append((pc,regbase+((off^2048)-2048),1<<f))
            elif n==2 and h>>13 in (5,6,7) and h&3 in (0,2):
                need(pc==0x6aeba and h==0xa008 and word(0x6aeb6)==0xfb040413)
                writes.append((pc,base-80,1))  # Xwchc sb a0,0(s0)
            if n==4 and ((w&127==111 and w>>7&31==1) or w&127==103): a5base=None
            pc+=n
        need(pc==hi)
    expected=[(0x35f5,1),(0x2ff0,4),(0x35cc,4),(0x35f4,1),(0x35aa,1),(0x35d0,1),(0x35a9,1),(0x3608,1),(0x2ff4,4),(0x33ae,1),(0x2fb0,1),(0x35f4,1),(0x3612,1),(0x35ab,1),(0x35f4,1)]
    need([(a-0x20000000,n) for _,a,n in writes]==expected)
    spans=[(a,n) for _,a,n in writes]
    for p,delta,rd in [(0x6d5e8,1492,9),(0x6d5fc,1508,8)]:
        need(window(p-8,4)==bytes.fromhex('41468145') and word(p-4)==(delta<<20|rd<<15|0x513))
        need(edges(window(p,8),p,0x2000039c)==[(hex(p),'AUIPC/JALR',1)])
        spans.append((base+delta,16))
    for p,t in [(0x6d5dc,0x4600e),(0x6aece,0x6ae4e),(0x6d636,0x440c2),(0x6aeea,0x440c2)]:
        need(edges(window(p,4),p,t)==[(hex(p),'JAL',1)])
    need(all(a+n<=0x20003220 or a>=0x20003224 for a,n in spans))
    print('PASS: 15 direct store sites and 2 bounded fills disjoint from cfg+52; both record-read edges checked')


if __name__=='__main__': check(Path(sys.argv[1]).read_bytes())
