"""Bounded V1.31/Xwchc scan projection; start at the scan, not scheduler entry."""
from collections import ChainMap

def check(x):
    if not x: raise ValueError('scheduler selection mismatch')

def bind(image):
    # Each block has its original RAM PC minus 0x20000000; carrier offset is +0x270.
    for off,raw in [(0x828,'9307c41903a7491e9033130ac4198347c41993961700ba969622c9ca8347c41963eec708'),(0x8d4,'850793f7f70f230ef418e3ecc7f48db7'),(0x8e4,'86073e970e23231007000345c419b737002083a7471c13172500b73a0020ba979c43239e0a1c8297')]:
        b=bytes.fromhex(raw);check(image[0x270+off:0x270+off+len(b)]==b)
    return exercise

CUR=0x2000319c

def load(m,p,n):return sum(m[p+i]<<(8*i) for i in range(n))
def put(m,p,n,v):m.update({p+i:(v>>(8*i))&255 for i in range(n)})

def scan(m):
    base=load(m,0x200031e4,4);n=m[CUR+1];seen=[]
    check(0<=m[CUR]<n)  # do not model an initially invalid cursor
    for _ in range(n):
        i=m[CUR];p=base+2*i;seen.append(i)
        if load(m,p,2):
            i=m[CUR];check(i<n);p=base+2*i
            event=load(m,p,2);put(m,p,2,0);task=m[CUR]
            target=load(m,load(m,0x200031c4,4)+4*task,4)&~1
            put(m,0x200031dc,2,0)
            return seen,(task,event,target)
        m[CUR]=(i+1)&255
        if m[CUR]>=n:return seen,None
    raise ValueError('scan bound')

def exercise(mem):
    base=load(mem,0x200031e4,4);check(mem[CUR+1]==8 and load(mem,base+14,2)==0x8000)
    # No default for absent bytes. Inherited PC is after post, not scan PC.
    start=mem.get(CUR); nominal=None
    if start is not None and start<8:
        seen,nominal=scan(ChainMap({},mem));check(nominal is not None)
    for i in range(8):
        m=ChainMap({CUR:i},mem)
        for j in range(7):put(m,base+2*j,2,0)
        seen,args=scan(m);check(seen==list(range(i,8)) and args==(7,0x8000,0x465b4) and load(m,base+14,2)==0)
    m=ChainMap({CUR:6},mem);put(m,base+12,2,0x41);seen,args=scan(m)
    check(seen==[6] and args[:2]==(6,0x41) and load(m,base+14,2)==0x8000)
    m=ChainMap({CUR:7},mem);put(m,base+14,2,0x8005);seen,args=scan(m)
    check(args==(7,0x8005,0x465b4))
    return start,nominal
