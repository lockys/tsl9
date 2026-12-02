"""Bounded check of the fourth settings page after the fill returns. Pass rasm2 executable as argv[1]."""
import hashlib, re, subprocess, sys
from pathlib import Path

b=Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
if hashlib.sha256(b).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image')
start,end=0x12f98,0x1304a
rows=[]; pc=start
for line in subprocess.check_output([sys.argv[1],'-a','riscv','-b','32','-s',hex(start),'-D',b[start-0x8000:end-0x8000].hex()],text=True).splitlines():
    addr,n,raw,ins=line.split(None,3); n=int(n)
    if int(addr,16)!=pc or n not in (2,4) or bytes.fromhex(raw)!=b[pc-0x8000:pc-0x8000+n]: raise ValueError('disassembly')
    pc+=n; rows.append(ins.replace(',','').split())
if pc!=end: raise ValueError('truncated')
constants=[0xff000000,0x99800300,0xff04,0x49aa023,0x30000ff,0xff089b00,0xa0230000,0xff089c,0x9f000300,0xff00ff0c,0xc9e9803,0x3ff00ff]
masks=[512,0,2,1<<25,0,1<<17,0,512,0,2,1<<25,0]
for variant in range(130):
    buf=bytearray([255 if variant==129 else 0]*256); bit=0
    if variant<128:
        for i,m in enumerate(masks):
            if m:
                buf[i*4:i*4+4]=(m*((variant>>bit)&1)).to_bytes(4,'little'); bit+=1
    want=buf.copy(); want[255]=90; want[48]=0
    for i,(v,m) in enumerate(zip(constants,masks)):
        p=i*4; want[p:p+4]=(v|(int.from_bytes(buf[p:p+4],'little')&m)).to_bytes(4,'little')
    r={'zero':0}; writes=[]; reads=[]
    for op,d,*args in rows:
        a=args[0]
        if op in ('li','lui'): r[d]=int(a,0)<<(12 if op=='lui' else 0)
        elif op in ('addi','andi','or','and'):
            x=r[a]; y=int(args[1],0) if op.endswith('i') else r[args[1]]
            r[d]=(x+y if op=='addi' else x|y if op=='or' else x&y)&0xffffffff
        elif op=='lw' and (d,a)==('ra','12(sp)'): continue # stack is separate; ra not used for page data
        elif op in ('lw','sw','sb'):
            p=int(re.fullmatch(r'(\d+)\(s0\)',a)[1]); n=1 if op=='sb' else 4
            if op=='lw': reads.append(p); r[d]=int.from_bytes(buf[p:p+n],'little')
            else: writes.append((p,n)); buf[p:p+n]=(r[d]&((1<<(8*n))-1)).to_bytes(n,'little')
        else: raise ValueError(op)
    order=[(255,1)]+[(i,4) for i in range(0,40,4)]+[(48,1),(40,4),(44,4)]
    if buf!=want or reads!=[0,8,12,20,28,36,40] or writes!=order: raise ValueError(variant)
print('PASS: 128 retained-bit combinations and zero/FF controls; 7 page reads, 14 ordered page stores')
