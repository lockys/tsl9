"""APP-only control-flow slice. Normal provider/writer returns are injected;
prior settings and page data are not replayed. Run from checkout root.
"""
from hashlib import sha256
from pathlib import Path

APP = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin')

def sx(x,n): return x-((x>>(n-1))<<n)

def trace(b,mark,entry_sp):
    def u(p,n): return int.from_bytes(b[p-0x8000:p-0x8000+n],'little')
    def check(p,raw):
        if b[p-0x8000:p-0x8000+len(raw)]!=raw: raise ValueError(hex(p))
    def jal(p,rd):
        w=u(p,4)
        if w&4095!=rd*128+0x6f: raise ValueError('jal')
        d=(w>>31)<<20|(w>>12&255)<<12|(w>>20&1)<<11|(w>>21&1023)<<1
        return p+sx(d,21)
    ra=0x9268; sp=entry_sp; stack={}; providers=[]
    if jal(ra-4,1)!=0x131c2: raise ValueError('entry')
    check(0x131c8,b'\x41\x11'); check(0x131d2,b'\x06\xc6'); sp-=16; stack[sp+12]=ra
    # Skip to last guard on the assumption that intervening calls returned normally.
    check(0x132ec,bytes.fromhex('9307a005630af700')); p=0x13304 if mark==90 else 0x132f4
    check(p,bytes.fromhex('b2404101')); ra=stack[sp+12]; sp+=16
    if mark==90: check(0x13308,bytes.fromhex('8280'))
    else:
        if jal(0x132f8,0)!=0x13108: raise ValueError('repair tail')
        check(0x1310c,bytes.fromhex('4111')); check(0x1311a,bytes.fromhex('06c6')); sp-=16; stack[sp+12]=ra
        check(0x13124,bytes.fromhex('8297')); providers.append('fill'); ra=0x13126
        check(ra,bytes.fromhex('9307a0052302f4082244b2404101')); ra=stack[sp+12]; sp+=16
        if jal(0x13134,0)!=0x130d6: raise ValueError('copy tail')
        check(0x130dc,bytes.fromhex('6d7123261110')); sp-=272; stack[sp+268]=ra
        check(0x130f0,bytes.fromhex('8297')); providers.append('copy'); ra=0x130f2
        if jal(0x130fc,1)!=0x9c0a: raise ValueError('writer');
        providers.append('writer'); check(0x13100,bytes.fromhex('8320c11051618280')); ra=stack[sp+268]; sp+=272
    if (ra,sp)!=(0x9268,entry_sp): raise ValueError('caller restoration')
    h=u(ra,2)
    if h&0xe003!=0x2001: raise ValueError('not RV32 c.jal')
    d=((h>>12&1)<<11)|((h>>11&1)<<4)|((h>>9&3)<<8)|((h>>8&1)<<10)|((h>>7&1)<<6)|((h>>6&1)<<7)|((h>>3&7)<<1)|((h>>2&1)<<5)
    if ra+sx(d,12)!=0x8e88: raise ValueError('next initializer')
    check(0x8e88,bytes.fromhex('011122cc370404003c44056606ce1306c6848145172500201305052f26ca8297'))
    length=4096+sx(u(0x8e96,4)>>20,12); dst=0x8e9c+(u(0x8e9c,4)&0xfffff000)+sx(u(0x8ea0,4)>>20,12)
    if (dst,length,jal(0x8ea8,1))!=(0x2000b18c,2124,0x199e2): raise ValueError('fill handoff')
    return providers

if __name__=='__main__':
    b=APP.read_bytes()
    if sha256(b).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('APP identity')
    for s in (0x2000fe00,0x2000ffc0):
        for m in range(256):
            if trace(b,m,s)!=([] if m==90 else ['fill','copy','writer']): raise ValueError(m)
    print('PASS: 2 skip and 510 repair projections return to 9268; next fill request 2124, next direct call 199e2')
