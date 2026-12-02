#!/usr/bin/env python3
"""Image boundary and five source-backed windows, not a mode reachability proof."""
import hashlib, json, runpy, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BIN=ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CLANG=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
SPEC=ROOT/'experiments/tsl9-irq-initializer/spec-v1.json'
SOURCES={'record_mode_row_data.c':{1:'.rodata.tsl9_record_mode_read_window_1a088',3:'.rodata.tsl9_record_mode_read_window_1a0a8'},'lookup_mode_rows.c':{2:'.rodata.tsl9_lookup_mode_row_2_1a098',4:'.rodata.tsl9_lookup_mode_row_4_1a0b8',5:'.rodata.tsl9_lookup_mode_row_5_1a0c8'}}
def sha(x): return hashlib.sha256(x).hexdigest()
def need(x,msg):
    if not x: raise ValueError(msg)
def match(image,mode,data,address):
    start=0x1a078+16*mode
    need(address==start,'wrong placement')
    need(len(data)==16 and data==image[start-0x8000:start-0x8000+16],'row bytes differ')
def main():
    image=BIN.read_bytes()
    need(len(image)==76800 and sha(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','BIN identity')
    # Decode the AUIPC/ADDI base from the original instruction bytes, including signed immediate.
    au=int.from_bytes(image[0xcf4e-0x8000:0xcf52-0x8000],'little')
    ad=int.from_bytes(image[0xcf52-0x8000:0xcf56-0x8000],'little')
    imm=ad>>20; imm=imm-4096 if imm&2048 else imm
    need(au&127==0x17 and ad&0x707f==0x13 and (au>>7)&31==(ad>>7)&31==(ad>>15)&31==15,'address pair')
    base=(0xcf4e+(au&0xfffff000)+imm)&0xffffffff
    need(base==0x1a078,'address base')
    addresses=[base+16*mode+column for mode in range(256) for column in range(16)]
    inside=[a for a in addresses if 0x8000<=a<0x1ac00]
    outside=[a for a in addresses if not 0x8000<=a<0x1ac00]
    need(len(set(addresses))==4096 and len(inside)==2952 and len(outside)==1144,'domain split')
    need(base+16*183+15==0x1abf7 and base+16*184+7==0x1abff and base+16*184+8==0x1ac00,'row boundary')
    need(all(base+16*185+c>=0x1ac00 for c in range(16)),'next row boundary')
    spec=json.loads(SPEC.read_bytes()); need(sha(CLANG.read_bytes())==spec['tools']['clang.exe'],'compiler identity')
    ELF=runpy.run_path(str(ROOT/spec['reader']))['ELF']
    with tempfile.TemporaryDirectory() as temp:
        for filename, rows in SOURCES.items():
            source=ROOT/'src/native/receive'/filename; original=source.read_bytes()
            for lang in ('c','cpp'):
                obj=Path(temp)/(filename+lang+'.o')
                p=subprocess.run([str(CLANG),*spec['flags'][lang],'-c',str(source),'-o',str(obj)],capture_output=True,text=True)
                need(p.returncode==0,'compile '+filename+' '+lang+': '+p.stderr)
                need(source.read_bytes()==original,'source changed during compile')
                elf=ELF(obj); need(elf.header[0]==1 and elf.header[1]==243 and not elf.program_headers,'object header')
                for mode,section in rows.items():
                    sec=elf.section(section); data=elf.data(sec); start=base+16*mode
                    match(image,mode,data,start)
                    bad=bytearray(data); bad[0]^=1
                    for argument, message in ((bytes(bad),'row bytes differ'),(data,'wrong placement')):
                        try: match(image,mode,argument,start if message=='row bytes differ' else start+1)
                        except ValueError as exc: need(str(exc)==message,'wrong negative failure')
                        else: raise ValueError('negative accepted')
                    print(lang,'mode',mode,hex(start),'16 bytes match BIN; byte and placement controls rejected')
    print('PASS: 4096 conservative combinations, 2952 inside image, 1144 outside; mode 184 splits at column 8.')
    print('Read address domain conditional on existing consumer analysis; no reachability, complete table, actual ROM or hardware proof.')
if __name__=='__main__': main()
