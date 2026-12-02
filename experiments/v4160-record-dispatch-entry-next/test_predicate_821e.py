#!/usr/bin/env python3
"""Offline finite BIN decoder and host differential test; works with python -O."""
import sys
sys.dont_write_bytecode = True
import ctypes as C
import hashlib
import random
import subprocess
import tempfile
from pathlib import Path
import test as entry
import test_next_12a14 as previous

HERE = Path(__file__).resolve().parent
MASK = 0xffffffff
need = entry.require
EXPECTED = [('addi',15,3,84),('lw',15,15,0),('lbu',14,15,4),
 ('li',15,0),('andi',14,8),('bnez',14,38),('li',14,2),('li',15,0),
 ('bltu',14,10,38),('addi',15,3,192),('add',15,15,10),
 ('lbu',15,15,1),('sltiu',15,15,3),('mv',10,15),('ret',1)]

def decode(code):
    rows=[]; i=0
    while i < len(code):
        need(i+2 <= len(code), 'truncated halfword')
        h=int.from_bytes(code[i:i+2], 'little'); wide=(h&3)==3
        width=4 if wide else 2
        need(i+width <= len(code), 'truncated instruction')
        w=int.from_bytes(code[i:i+width], 'little'); off=i
        if wide:
            op=w&127; f=(w>>12)&7; rd=(w>>7)&31; rs=(w>>15)&31
            imm=entry.sx(w>>20,12)
            if op==0x13 and f in (0,3): row=('addi' if f==0 else 'sltiu',rd,rs,imm)
            elif op==3 and f==4: row=('lbu',rd,rs,imm)
            elif op==0x63 and f==6:
                imm=((w>>31)<<12)|(((w>>7)&1)<<11)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)
                row=('bltu',rs,(w>>20)&31,off+entry.sx(imm,13))
            else: raise ValueError('unsupported word')
        elif h&3==0 and h>>13==2:
            row=('lw',8+((h>>2)&7),8+((h>>7)&7),((h>>10)&7)*8+((h>>6)&1)*4+((h>>5)&1)*64)
        elif h&3==1 and h>>13==2 and (h>>7)&31:
            row=('li',(h>>7)&31,entry.sx(((h>>12)&1)*32+((h>>2)&31),6))
        elif h&3==1 and h>>13==4 and (h>>10)&3==2:
            row=('andi',8+((h>>7)&7),entry.sx(((h>>12)&1)*32+((h>>2)&31),6))
        elif h&3==1 and h>>13==7:
            imm=(((h>>12)&1)<<8)|(((h>>10)&3)<<3)|(((h>>5)&3)<<6)|(((h>>3)&3)<<1)|(((h>>2)&1)<<5)
            row=('bnez',8+((h>>7)&7),off+entry.sx(imm,9))
        elif h==0x8082: row=('ret',1)
        elif h&3==2 and h>>13==4 and (h>>7)&31 and (h>>2)&31:
            rd=(h>>7)&31; rs=(h>>2)&31
            row=('add',rd,rd,rs) if h&0x1000 else ('mv',rd,rs)
        else: raise ValueError('unsupported compressed')
        rows.append((off,width,row)); i+=width
    return rows

class State(C.Structure):
    _fields_=[(n,C.c_uint32) for n in ('gp','ra','a0','a4','a5','pc')]
READ=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint32,C.c_uint32)

def oracle(rows, state, mem):
    r=[0]*32; r[3],r[1],r[10],r[14],r[15],_=state
    table={off:(width,row) for off,width,row in rows}; off=0; events=[]
    for _ in range(30):
        need(off in table, 'branch outside decoded span'); width,row=table[off]; op=row[0]; nxt=off+width
        if op in ('addi','add'): r[row[1]]=(r[row[2]]+(row[3] if op=='addi' else r[row[3]]))&MASK
        elif op in ('lw','lbu'):
            addr=(r[row[2]]+row[3])&MASK; size=4 if op=='lw' else 1
            value=sum(mem.get((addr+j)&MASK,0)<<(8*j) for j in range(size))
            events.append((addr,size,value)); r[row[1]]=value
        elif op=='li': r[row[1]]=row[2]&MASK
        elif op=='andi': r[row[1]] &= row[2]&MASK
        elif op=='bnez': nxt=row[2] if r[row[1]] else nxt
        elif op=='bltu': nxt=row[3] if r[row[1]]<r[row[2]] else nxt
        elif op=='sltiu': r[row[1]]=int(r[row[2]] < (row[3]&MASK))
        elif op=='mv': r[row[1]]=r[row[2]]
        elif op=='ret': return (r[3],r[1],r[10],r[14],r[15],r[1]&~1),events
        else: raise ValueError('unknown decoded op')
        r[0]=0; off=nxt
    raise ValueError('instruction limit')

def build(tmp,cpp):
    vc=r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    dll=Path(tmp)/('predicate_cpp.dll' if cpp else 'predicate_c.dll')
    batch=Path(tmp)/('predicate_cpp.cmd' if cpp else 'predicate_c.cmd')
    flags='/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text(f'@echo off\ncall "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{HERE / "predicate_821e.c"}" /link /OUT:"{dll}"\n')
    subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=tmp,check=True)
    lib=C.CDLL(str(dll)); lib.predicate_821e.argtypes=[C.POINTER(State),READ,C.c_void_p]; lib.predicate_821e.restype=None
    return lib

def run():
    image=entry.BIN.read_bytes()
    need(len(image)==76800 and hashlib.sha256(image).hexdigest()==entry.PIN,'whole BIN pin')
    code=image[0x21e:0x248]; rows=decode(code)
    need(hashlib.sha256(code).hexdigest()=='4af30f18b196e304a5b6d30bb167ee2a02c567c4ffcf4e36bb4f72e6204bcdcd','span pin')
    need([r[2] for r in rows]==EXPECTED and len(rows)==15,'decoded operands and targets')
    for off,width,_ in rows:
        bad=bytearray(code); bad[off] ^= 4
        try: altered=decode(bad)
        except ValueError: continue
        need(altered!=rows,'instruction mutation undetected')
    for bad in (code[:-1], b'\0\0'+code[2:]):
        try: decode(bad)
        except ValueError: continue
        raise ValueError('invalid encoding accepted')
    prior=image[0xaa14:0xaa26]
    need(decode_prior(prior),'previous BIN decode')
    rng=random.Random(0x821e); coverage=set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs=[(build(tmp,cpp),previous.build(tmp,cpp)) for cpp in (False,True)]
        indexes=[0,1,2,3,4,0x7fffffff,0x80000000,0xfffffffe,0xffffffff]
        for case in range(3000):
            gp=([0,0xffffff00,0xffffffac,0xffffffff,0x20000000][case%5] if case<900 else rng.getrandbits(32))
            index=indexes[case%len(indexes)] if case<1800 else rng.getrandbits(32)
            ptraddr=(gp+84)&MASK; stateaddr=(gp+193+index)&MASK
            ptr=([((ptraddr-4)&MASK),((stateaddr-4)&MASK),0xfffffffd,0xffffffff,rng.getrandbits(32)][case%5])
            mem={}
            def put(addr,value,size):
                for j in range(size): mem[(addr+j)&MASK]=(value>>(8*j))&255
            put(ptraddr,ptr,4); put((ptr+4)&MASK,[0,8,255,7][case%4],1); put(stateaddr,[0,1,2,3,255][case%5],1)
            before=(gp,rng.getrandbits(32),index,rng.getrandbits(32),rng.getrandbits(32),0x821e)
            expected,events=oracle(rows,before,mem); coverage.add((len(events),expected[2]))
            for lib,_ in libs:
                actual=[]
                @READ
                def read(_ctx,addr,size):
                    v=sum(mem.get((addr+j)&MASK,0)<<(8*j) for j in range(size)); actual.append((addr,size,v)); return v
                s=State(*before); lib.predicate_821e(C.byref(s),read,None)
                need((tuple(getattr(s,n) for n,_ in State._fields_),actual)==(expected,events),f'case {case}')
        need({(2,0),(3,0),(3,1)} <= coverage, f'paths {coverage}')
        # Execute the preceding actual 12a14 projection before predicate, shared bytes.
        for lib,prev in libs:
            for first, record_value in ((0,1),(1,1),(0,2)):
                mem={0x100:record_value,0x101:0,0x2054:0x00,0x2055:0x30,0x2056:0,0x2057:0,0x3004:0,0x20c1:2}
                trace=[]
                @previous.READ
                def half(_ctx,addr):
                    v=mem.get(addr,0)|(mem.get((addr+1)&MASK,0)<<8); trace.append((addr,2,v)); return v
                ps=previous.State(0,0x100,7,0x2000,first,9,10,0x12a14)
                prev.next_12a14(C.byref(ps),half,None)
                if first == 0 and record_value != 1:
                    need(ps.pc == 0x12a5e and trace == [(0x100,2,record_value)], 'prior reject without predicate reads')
                    continue
                need(ps.pc==0x821e and ps.a0==0 and ps.ra==0x12a26,'prior call boundary')
                before=(ps.gp,ps.ra,ps.a0,ps.a4,ps.a5,ps.pc); expected,events=oracle(rows,before,mem)
                @READ
                def read(_ctx,addr,size):
                    v=sum(mem.get((addr+j)&MASK,0)<<(8*j) for j in range(size)); trace.append((addr,size,v)); return v
                s=State(*before); lib.predicate_821e(C.byref(s),read,None)
                need(tuple(getattr(s,n) for n,_ in State._fields_)==expected and trace==([(0x100,2,1)] if not first else [])+events,'chained result/order')
        kernel=C.WinDLL('kernel32',use_last_error=True); kernel.FreeLibrary.argtypes=[C.c_void_p]; kernel.FreeLibrary.restype=C.c_int
        for pair in libs:
            for lib in pair: need(kernel.FreeLibrary(lib._handle)!=0,'FreeLibrary')
    print('PASS: BIN decoder, instruction mutations, 3000 C11/C++17 differential cases and 12a14 chain')

def decode_prior(code):
    return code.hex()=='11e50357040085476311f7040145ef50cfff' and previous.decode(code)==previous.EXPECTED

if __name__=='__main__': run()
