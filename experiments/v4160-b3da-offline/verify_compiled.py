#!/usr/bin/env python3
"""Isolated B3DA candidate only: no firmware integration or device claim."""
import hashlib
import importlib.util
import json
import struct
import sys
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OTHER=HERE.parent/'v4160-8202-offline-leaf'
sys.path.insert(0,str(OTHER))
import verify
spec=importlib.util.spec_from_file_location('v8202_compiler',OTHER/'verify_compiled.py')
helper=importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
PC=0xb3da
TARGET=0x2000bef6
EXPECTED=bytes.fromhex('171500200355c5b18280')
SECTION='.text.tsl9_b3da'
IMAGE=ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOL=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS={'clang.exe':'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
      'ld.lld.exe':'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}


def need(value,message):
    if not value: raise ValueError(message)


def decode_leaf(raw,pc=PC):
    need(len(raw)==10,'leaf length')
    auipc,load,ret=struct.unpack('<IIH',raw)
    need((auipc&0xfff)==0x517,'expected auipc a0')
    need((load&0xfffff)==0x55503,'expected lhu a0, imm(a0)')
    need(ret==0x8082,'expected c.jr ra')
    high=auipc&0xfffff000
    if high&0x80000000: high-=1<<32
    low=load>>20
    if low&0x800: low-=0x1000
    return (pc+high+low)&0xffffffff


def experiment():
    image=IMAGE.read_bytes()
    need(hashlib.sha256(image).hexdigest()==verify.IMAGE_SHA256,'firmware SHA-256')
    original=image[PC-verify.IMAGE_BASE:PC-verify.IMAGE_BASE+10]
    need(original==EXPECTED and decode_leaf(original)==TARGET,'original instructions')
    for name,digest in PINS.items():
        need(hashlib.sha256((TOOL/name).read_bytes()).hexdigest()==digest,'tool identity '+name)
    source=(HERE/'candidate.c').read_text(encoding='utf-8')
    variants={'original':source,
              'signed':source.replace('unsigned short tsl9_b3da_data','signed short tsl9_b3da_data'),
              'increment':source.replace('return tsl9_b3da_data;', 'return tsl9_b3da_data + 1;'),
              'constant':source.replace('return tsl9_b3da_data;', 'return 0;')}
    need(len(set(variants.values()))==4,'mutation anchors')
    results={}
    with tempfile.TemporaryDirectory(prefix='tsl9-b3da-') as temp:
        root=Path(temp)
        for lang,std in (('c','c11'),('c++','c++17')):
            rows={}
            for name,content in variants.items():
                src,obj,elf,script=(root/'unit.c',root/'unit.o',root/'unit.elf',root/'layout.ld')
                src.write_text(content,encoding='utf-8')
                helper.run([TOOL/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac_zicsr',
                            '-mabi=ilp32','-Oz','-fpic','-mno-relax','-ffreestanding','-fno-builtin',
                            '-x',lang,'-std='+std,'-c',src,'-o',obj])
                cases=(('correct',TARGET),('wrong-address',TARGET+2)) if name=='original' else (('correct',TARGET),)
                for label,address in cases:
                    script.write_text(f'tsl9_b3da_data = {address:#x};\nSECTIONS {{ {SECTION} {PC:#x} : {{ *({SECTION}) }} }}\n',encoding='ascii')
                    helper.run([TOOL/'ld.lld.exe','--no-relax','-T',script,obj,'-o',elf])
                    old=verify.PC
                    try:
                        verify.PC=PC
                        leaf=helper.executable_section(elf.read_bytes())
                    finally: verify.PC=old
                    matches=leaf==original
                    need(matches==(name=='original' and label=='correct'),lang+' '+name+' '+label)
                    rows[name+'-'+label]={'bytes':leaf.hex(),'matches':matches}
            results[lang]=rows
    for name,digest in PINS.items():
        need(hashlib.sha256((TOOL/name).read_bytes()).hexdigest()==digest,'tool changed '+name)
    need(hashlib.sha256(IMAGE.read_bytes()).hexdigest()==verify.IMAGE_SHA256,'firmware changed')
    return {'isolated_checks_passed':True,'passed':False,'pc':hex(PC),'target':hex(TARGET),
            'cases':results,'limitations':['RAM address is numeric witness, not device proof',
            'isolated link does not establish caller ABI or full image integration',
            'tool dependencies not fully pinned','not flashable or device tested']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,struct.error) as e: print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
