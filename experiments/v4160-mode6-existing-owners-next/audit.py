#!/usr/bin/env python3
"""Three original-source objects jointly back the conditional mode-6 window.

Original-coordinate section placement is assumed, not performed by a linker.
No mode reachability, original object extent or physical behavior is asserted.
"""
import copy, hashlib, json, re, runpy, subprocess, tempfile
from types import SimpleNamespace
from pathlib import Path
R=Path(__file__).resolve().parents[2]
BIN=R/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CLANG=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
SPEC=R/'experiments/tsl9-record-field-transitions/spec-v1.json'
ROWS=[('record_field_transitions.c','.rodata.tsl9_record_field_transitions_data_1a0d8',0x1a0d8,3),('opaque_allowed_gaps.c','.rodata.tsl9_opaque_gap_0001a0db',0x1a0db,1),('record_dispatch_tables.c','.rodata.tsl9_remaining_record_dispatch_static_data_1a0dc',0x1a0dc,96)]
def sha(x): return hashlib.sha256(x).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def compose(image,sections):
    need(len(sections)==3,'owner count'); window={}
    for (filename,name,address,size),(actual_name,actual_address,data) in zip(ROWS,sections):
        need((name,address,size)==(actual_name,actual_address,len(data)),'owner section, position or size')
        need(data==image[address-0x8000:address-0x8000+size],'owner bytes differ from BIN')
        for i,b in enumerate(data):
            at=address+i
            need(at not in window,'owner overlap'); window[at]=b
    need(all(i in window for i in range(0x1a0d8,0x1a0e8)),'row gap')
    return bytes(window[i] for i in range(0x1a0d8,0x1a0e8))
def materialize(elf,sec):
    """Apply ADD32/SUB32 from symbol-name address witnesses, not a real link."""
    raw=elf.data(sec); need(raw==bytes(96),'unexpected relocation input')
    rel=[r for r in elf.relocations if r['section']==sec['index']]
    need(len(rel)==48,'relocation count')
    result=bytearray(raw)
    for i in range(24):
        add,sub=rel[2*i:2*i+2]
        need((add['offset'],add['type'],add['addend'])==(4*i,35,0) and (sub['offset'],sub['type'],sub['addend'])==(4*i,39,0),'relocation pair')
        target=elf.symbols[add['symbol']]['name']; base=elf.symbols[sub['symbol']]['name']
        m=re.fullmatch(r'tsl9_remaining_record_dispatch_block_([0-9a-f]+)',target)
        need(m is not None and base=='tsl9_remaining_record_dispatch_static_data_1a0dc','relocation symbols')
        value=(int(m.group(1),16)-0x1a0dc)&0xffffffff
        result[4*i:4*i+4]=value.to_bytes(4,'little')
    return bytes(result)

def main():
    image=BIN.read_bytes(); need(len(image)==76800 and sha(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','BIN identity')
    spec=json.loads(SPEC.read_bytes()); need(sha(CLANG.read_bytes())==spec['tools']['clang.exe'],'compiler identity')
    ELF=runpy.run_path(str(R/spec['reader']))['ELF']
    with tempfile.TemporaryDirectory() as td:
        for lang in ('c','cpp'):
            sections=[]
            for filename,name,address,size in ROWS:
                source=R/'src/native/receive'/filename; before=source.read_bytes(); obj=Path(td)/(filename+lang+'.o')
                p=subprocess.run([str(CLANG),*spec['flags'][lang],'-c',str(source),'-o',str(obj)],capture_output=True,text=True)
                need(p.returncode==0,'compile '+filename+' '+lang+': '+p.stderr)
                need(before==source.read_bytes(),'source changed during compile')
                elf=ELF(obj); need(elf.header[0]==1 and elf.header[1]==243 and not elf.program_headers,'object header')
                sec=elf.section(name); need(sec['type']==1 and sec['flags']&2,'section flags')
                if filename=='record_dispatch_tables.c':
                    data=materialize(elf,sec)
                    rel=copy.deepcopy(elf.relocations)
                    first=next(r for r in rel if r['section']==sec['index'])
                    first['type']=39
                    fake=SimpleNamespace(data=elf.data,relocations=rel,symbols=elf.symbols)
                    try: materialize(fake,sec)
                    except ValueError as ex: need(str(ex)=='relocation pair','relocation mutant wrong failure')
                    else: raise ValueError('relocation mutant accepted')
                else: data=elf.data(sec)
                sections.append((name,address,data))
            row=compose(image,sections)
            for i in range(3):
                bad=list(sections); n,a,data=bad[i]; altered=bytearray(data); altered[0]^=1; bad[i]=(n,a,bytes(altered))
                try: compose(image,bad)
                except ValueError as ex: need(str(ex)=='owner bytes differ from BIN','bad byte wrong failure')
                else: raise ValueError('byte mutant accepted')
                bad=list(sections); n,a,data=bad[i]; bad[i]=(n,a+1,data)
                try: compose(image,bad)
                except ValueError as ex: need(str(ex)=='owner section, position or size','bad placement wrong failure')
                else: raise ValueError('placement mutant accepted')
            print(lang,'mode-6 bytes',row.hex(),'three source owners: 3+1+12 bytes; 6 mutations rejected')
    print('PASS: three conditional owners; middle byte opaque, 96-byte table from 24 relocation pairs and numerical name witnesses.')
    print('No actual link or proof symbol names imply target addresses, table extent, reachability, runtime or hardware.')
if __name__=='__main__': main()
