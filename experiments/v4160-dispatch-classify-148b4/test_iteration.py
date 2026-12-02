#!/usr/bin/env python3
"""C event projection vs independent arithmetic oracle; no CPU emulation."""
import ctypes
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
IMAGE=ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
VCVARS=Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat')
CODE='050693151600a29583d50500636fb50013831600130e010a8606f2962398b6f89376f30f1376f60f4dbf33f30501630d030013031700130e010a06077297231cb7f61377f30ff9bf33f31501e30c03fc13831700130e010a8607f2972392b7f89377f30fc1b7'
MASK=0xffffffff

def oracle(args):
    sp,s0,a2,a3,a4,a5,limit,mask1,mask2,x=args
    index=(a2+1)&MASK
    counts=[a3,a4,a5]
    if x<=limit: choice=0
    elif x&mask1: choice=1
    elif x&mask2: choice=2
    else: choice=None
    address=value=present=0
    if choice is not None:
        present=1; address=(sp+(48,24,36)[choice]+2*counts[choice])&MASK
        value=x; counts[choice]=(counts[choice]+1)&255
    return [(s0+2*index)&MASK,present,address,value,index&255,*counts,0x1488e]

def worker(path,mutant):
    u=ctypes.c_uint32; fn=ctypes.CDLL(str(path)).classify_step
    fn.argtypes=[u]*9+[ctypes.c_uint16,ctypes.POINTER(u)]; fn.restype=None
    image=IMAGE.read_bytes()
    if hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
    code=image[0x148b4-0x8000:0x1491a-0x8000]
    if code.hex()!=CODE: raise ValueError('instruction identity')
    spec=importlib.util.spec_from_file_location('instruction_projection',HERE/'instruction_projection.py')
    machine=importlib.util.module_from_spec(spec); spec.loader.exec_module(machine)
    mismatches=0
    for x in range(65536):
        args=(0xfffffff0,(x*0x10001)&MASK,(x^0xffffff80)&MASK,
              (x+255)&MASK,(x*17)&MASK,(x^0xffffffff)&MASK,2047,4096,8192,x)
        out=(u*9)(); fn(*args,out)
        expected=oracle(args)
        if machine.run(code,args)!=expected: raise ValueError('instruction/oracle mismatch at '+hex(x))
        if list(out)!=expected:
            mismatches+=1
            if not mutant: raise ValueError('comparison mismatch at '+hex(x))
    state=0x625c1234
    for i in range(4096):
        values=[]
        for j in range(10):
            state=(1664525*state+1013904223)&MASK
            values.append(state)
        # Include equal/overlapping masks and limits on both sides of the halfword.
        values[8] = values[7] if i&1 else values[8]
        values[9] &= 65535
        values[6] = (values[9], max(0,values[9]-1), 65535, 0)[i&3]
        out=(u*9)(); fn(*values,out)
        expected=oracle(values)
        if machine.run(code,values)!=expected: raise ValueError('instruction/oracle varied mismatch at '+str(i))
        if list(out)!=expected:
            mismatches+=1
            if not mutant: raise ValueError('varied register mismatch at '+str(i))
    if mutant and not mismatches: raise ValueError('mutant accepted')
    print(('mutant mismatches: '+str(mismatches)) if mutant else '65536 halfwords + 4096 varied-register C/oracle cases passed')

def main():
    if len(sys.argv)>1:
        worker(Path(sys.argv[1]),len(sys.argv)>2); return
    image=IMAGE.read_bytes()
    if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
    if image[0x148b4-0x8000:0x1491a-0x8000].hex()!=CODE: raise ValueError('instruction identity')
    source=(HERE/'iteration.c').read_text(encoding='utf-8')
    variants=[('base',source)]
    for name,old,new in [('threshold','value <= a0','value < a0'),('flag','value & a6','value & a7'),('address','sp + 24u','sp + 26u'),('counter','index & 255u','index & 127u')]:
        if source.count(old)!=1: raise ValueError('mutation anchor '+name)
        variants.append((name,source.replace(old,new)))
    with tempfile.TemporaryDirectory(prefix='tsl9-classify-') as td:
        folder=Path(td)
        for lang,flags in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,text in variants:
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); batch=folder/'build.cmd'
                src.write_text(text,encoding='utf-8')
                batch.write_text('@call "'+str(VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flags+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf-8')
                subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
                subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),str(dll)]+(['mutant'] if name!='base' else []),check=True)
    print('PASS: pinned original instruction projection and C vs arithmetic oracle; two host languages; four negative controls each')
    print('LIMIT: successful synthetic halfword access; no traps, MMIO, concurrency, ABI or device execution')

if __name__=='__main__': main()
