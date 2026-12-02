"""Bounded V1.31/Xwchc projection; CLI: python check_v131_a2_key_route.py CARRIER.
Missing dispatch words remain unknown. Nominal stack, stable mapping, successful reads.
"""
from hashlib import sha256
from pathlib import Path
import sys

def ck(ok):
    if not ok:raise ValueError('A2 route mismatch')

def bind(b):
    ck(sha256(b).hexdigest()=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22')
    for i,h in [(0x572c,'011122cc06ce2e8432c6ef9030129147b2456310f502b737002083a747f295c303a30700630f030022856244f24005610283b737002083a7c7f181c703a34700d5b7f2406244054505618280'),(0xf058,'411106c69720fb1fe78080a309c54825b240410182800145e5bf'),(0x270+0xa94,'b737002003c6473bb737002003a7473581476315f600814636858280ba861307c703835567fce389a5fe850793f7f70fcdb7')]:
        v=bytes.fromhex(h);ck(b[i:i+len(v)]==v)
    ck(0x4f05c+0x1ffb2000-1480==0x20000a94)
    return route

def get(m,p,n):return sum(m[(p+i)&0xffffffff]<<(8*i) for i in range(n))
def put(m,p,n,v):m.update({p+i:(v>>(8*i))&255 for i in range(n)})

def route(m,key,second,msg):
    n=get(m,0x200033b4,1);base=get(m,0x20003354,4);keys=[];kind=0
    for i in range(n):
        row=(base+60*i)&0xffffffff;v=get(m,row+2,2);keys.append(v)
        if v==key:
            if row:kind=get(m,row+12,1)
            break
    slot,off=(0x20002f24,0) if kind==4 else (0x20002f1c,4)
    try:table=get(m,slot,4)
    except KeyError:return keys,kind,('unknown',slot)
    if table:
        try:fn=get(m,table+off,4)
        except KeyError:return keys,kind,('unknown',(table+off)&0xffffffff)
        if fn:return keys,kind,('tail',fn&~1,second,msg)
    return keys,kind,('return',1)

if __name__=='__main__':
    f=bind(Path(sys.argv[1]).read_bytes());base=0x21000000;msg=0x22000020
    for match in (False,True):
        for k in range(256):
            m={0x200033b4:3};put(m,0x20003354,4,base)
            for i,v in enumerate((12,33 if match else 34,33 if match else 35)):
                put(m,base+60*i+2,2,v);put(m,base+60*i+12,1,k if i==1 else k^4)
            s,off=(0x20002f24,0) if match and k==4 else (0x20002f1c,4)
            def test(want):ck(f(m,33,65535,msg)==([12,33] if match else [12,34,35],k if match else 0,want))
            test(('unknown',s));put(m,s,4,0);test(('return',1));put(m,s,4,base+512)
            test(('unknown',base+512+off));put(m,base+512+off,4,0);test(('return',1));put(m,base+512+off,4,0x50101);test(('tail',0x50100,65535,msg))
    print('PASS: 512 first-match/miss and class cases, each checked at 5 dispatch boundaries')
