#!/usr/bin/env python3
"""Bounded offline ELF observation; never execute the generated target."""
import hashlib, json, os, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG, LD = TOOLS/'clang.exe', TOOLS/'ld.lld.exe'
PINS = {
 'manifest': ('src/source-build-manifest.json','466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
 'candidate': ('experiments/v4160-new-leaf-turn/leaf.c','e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
 'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin','0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
 'owner': ('src/native/receive/feature_state_records.c','19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3')}
TOOL_SHA = {CLANG:'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', LD:'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
NAME = 'tsl9_feature_state_records_provider_105c4'
ADDR = 0x105c4

def need(test, msg):
    if not test: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def snapshot():
    result = {k:(ROOT/p).read_bytes() for k,(p,_) in PINS.items()}
    for k,(_,v) in PINS.items(): need(sha(result[k]) == v, k+' pin mismatch')
    for p,v in TOOL_SHA.items(): need(sha(p.read_bytes()) == v, p.name+' pin mismatch')
    return result

def inspect(data, typ):
    def unpack(fmt, off):
        n = struct.calcsize(fmt); need(0 <= off <= len(data)-n, 'ELF bounds')
        return struct.unpack_from(fmt,data,off)
    h = unpack('<16sHHIIIIIHHHHHH',0)
    need(h[0] == b'\x7fELF\x01\x01\x01'+bytes(9) and h[1:4] == (typ,243,1), 'ELF identity')
    need(h[7] == 1 and h[8] == 52 and h[11] == 40 and h[12] > 0 and h[13] < h[12], 'ELF header')
    need(h[6]+40*h[12] <= len(data), 'section table bounds')
    if h[10]:
        need(h[9] == 32 and h[5]+32*h[10] <= len(data), 'program table bounds')
    else: need(h[5] == 0, 'empty program table')
    ph = [unpack('<8I',h[5]+32*i) for i in range(h[10])]
    for p in ph: need(p[1]+p[4] <= len(data), 'program file bounds')
    need(not any(p[0] == 1 for p in ph), 'PT_LOAD forbidden')
    if typ == 1: need(not ph, 'object program headers')
    rows = [unpack('<10I',h[6]+40*i) for i in range(h[12])]
    def content(r):
        need(r[3]+r[5] <= 0x100000000, 'section address bounds')
        if r[1] == 8: return b''
        need(r[4]+r[5] <= len(data), 'section file bounds')
        return data[r[4]:r[4]+r[5]]
    need(rows[h[13]][1] == 3, 'section names type')
    def string(buf, off):
        need(off < len(buf), 'string offset')
        end = buf.find(b'\0',off); need(end >= 0, 'string termination')
        return buf[off:end].decode('utf-8')
    names = content(rows[h[13]])
    sections = []
    for i,r in enumerate(rows):
        sections.append(dict(index=i,name=string(names,r[0]),type=r[1],flags=r[2],addr=r[3],offset=r[4],size=r[5],link=r[6],info=r[7],align=r[8],entsize=r[9],hex=content(r).hex()))
    symbols, reloc, addrsig = [], [], []
    for i,r in enumerate(rows):
        if r[1] == 2:
            need(r[6] < len(rows) and rows[r[6]][1] == 3 and r[9] == 16 and r[5]%16 == 0, 'symbol table')
            strings = content(rows[r[6]])
            for n in range(r[5]//16):
                no,val,sz,info,other,idx = unpack('<IIIBBH',r[4]+16*n)
                symbols.append(dict(table=i,index=n,name=string(strings,no),value=val,size=sz,bind=info>>4,type=info&15,other=other,shndx=idx))
        if r[1] in (4,9):
            width = 12 if r[1] == 4 else 8
            need(r[9] == width and r[5]%width == 0 and r[6] < len(rows) and r[7] < len(rows), 'reloc table')
            for n in range(r[5]//width):
                v=unpack('<IIi' if width==12 else '<II',r[4]+width*n)
                reloc.append(dict(section=sections[i]['name'],offset=v[0],symbol=v[1]>>8,type=v[1]&255,addend=v[2] if width==12 else None))
        if r[1] == 0x6fff4c03 or sections[i]['name'] == '.llvm_addrsig':
            need(r[1] == 0x6fff4c03 and r[6] < len(rows) and rows[r[6]][1] == 2, 'addrsig table')
            ids=[]; v=shift=0
            for b in content(r):
                need(shift < 35,'addrsig overflow'); v |= (b&127)<<shift
                if b&128: shift+=7
                else: ids.append(v); v=shift=0
            need(shift==0,'addrsig truncated')
            addrsig.append(dict(link=r[6],hex=content(r).hex(),indices=ids))
    for a in addrsig:
        table=[s for s in symbols if s['table']==a['link']]
        need(all(n < len(table) for n in a['indices']), 'addrsig index')
        a['names']=[table[n]['name'] for n in a['indices']]
    return dict(header=dict(type=typ,machine=h[2],flags=h[7],entry=h[4],phnum=h[10],program_headers=ph),sections=sections,symbols=symbols,relocations=reloc,addrsig=addrsig,sha256=sha(data))

def validate(elf, expected, typ):
    sections=elf['sections']; syms=elf['symbols']
    need(elf['header']['entry']==(0 if typ==1 else ADDR), 'entry address')
    allowed = ({'', '.strtab', '.text', '.leaf', '.comment', '.note.GNU-stack', '.riscv.attributes', '.llvm_addrsig', '.symtab'} if typ==1 else
               {'', '.strtab', '.text', '.leaf', '.comment', '.riscv.attributes', '.symtab', '.shstrtab'})
    need(len(sections)==len(allowed) and {s['name'] for s in sections}==allowed, 'section inventory: '+repr([s['name'] for s in sections]))
    leaf=next(s for s in sections if s['name']=='.leaf')
    need((leaf['type'],leaf['flags'],leaf['addr'],leaf['size']) == (1,6,0 if typ==1 else ADDR,12), 'leaf metadata')
    need(all(s['index']==leaf['index'] or not s['flags']&2 or s['size']==0 for s in sections), 'allocatable contamination')
    need(sum(s['type']==2 for s in sections)==1, 'symtab inventory')
    found=[s for s in syms if s['name']==NAME]
    need(len(found)==1 and (found[0]['bind'],found[0]['type'],found[0]['other'],found[0]['shndx'],found[0]['value'],found[0]['size']) == (1,2,0,leaf['index'],0 if typ==1 else ADDR,12), 'leaf symbol')
    need(all(s['bind']==0 or s['name']==NAME for s in syms), 'foreign symbol')
    need(not any(s['type'] in (4,9) for s in sections) and not elf['relocations'], 'relocation contamination')
    if typ==1: need(len(elf['addrsig'])==1 and elf['addrsig'][0]['names']==[NAME], 'addrsig')
    else: need(not elf['addrsig'], 'linked addrsig')
    need(bytes.fromhex(leaf['hex'])==expected, 'leaf bytes differ')
    need(elf['sha256']==('4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c' if typ==1 else 'fe4b3f31080ee42012ff0ce963d7f5a8a75804ada7232c3b8718bf1d00976988'), 'whole ELF bytes differ')
    return leaf['hex']

def validate_owner(elf, expected):
    need(elf['header']['type']==1 and elf['header']['machine']==243 and elf['header']['flags']==1 and elf['header']['entry']==0, 'owner ELF identity')
    sections=elf['sections']; matches=[s for s in elf['symbols'] if s['name']==NAME]
    need(len(matches)==1, 'owner target symbol')
    symbol=matches[0]
    need(0 < symbol['shndx'] < len(sections), 'owner target symbol')
    section=sections[symbol['shndx']]
    need(section['name']=='.text.'+NAME and sum(s['name']==section['name'] for s in sections)==1, 'owner target section identity')
    need((section['type'],section['flags'],section['addr'],section['size'])==(1,6,0,12), 'owner target section metadata')
    need((symbol['bind'],symbol['type'],symbol['other'],symbol['value'],symbol['size'])==(1,2,0,0,12), 'owner target symbol metadata')
    need(not any(r['section'] in ('.rela'+section['name'],'.rel'+section['name']) for r in elf['relocations']), 'owner target relocations')
    need(bytes.fromhex(section['hex'])==expected, 'owner target bytes differ')
    return symbol, section

def run_cmd(argv, d, env, ok=True):
    p=subprocess.run([str(x) for x in argv],cwd=d,env=env,capture_output=True,timeout=60)
    if ok: need(p.returncode==0, 'command failed: '+p.stderr.decode('utf-8','replace'))
    return dict(argv=[str(x) for x in argv],exit=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'))

def rejected(fn, reason):
    try: fn()
    except ValueError as e:
        need(str(e)==reason, 'wrong rejection: '+str(e)); return reason
    raise ValueError('negative accepted: '+reason)

def run():
    data=snapshot(); need(len(data['bin'])==76800,'bin length')
    ref=data['bin'][ADDR-0x8000:ADDR-0x8000+12]
    need(ref.hex()=='034535007115133515008280','reference window')
    profiles=json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    need(set(profiles)=={'c','cpp'} and all(isinstance(v,list) and all(isinstance(x,str) for x in v) for v in profiles.values()),'profiles')
    owner=data['owner'].decode('utf-8')
    body=owner.split('REGION void '+NAME+'(void)',1)[1].split('\n}',1)[0]
    need('PORT(' in body and 'LIVE;' in body and '__asm__' in owner,'owner asm witness')
    result=dict(status='INCOMPLETE_FAIL_CLOSED',passed=False,checks_passed=False,pins={k:sha(v) for k,v in data.items()},reference=ref.hex(),profiles=profiles,owner_asm=True,cases={})
    with tempfile.TemporaryDirectory(prefix='offline-',dir=HERE) as t:
        d=Path(t); env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}; env.update(TEMP=t,TMP=t,TMPDIR=t)
        src=d/'leaf.c'; src.write_bytes(data['candidate'])
        layout=d/'layout.ld'; layout.write_text('PHDRS { none PT_NULL; }\nSECTIONS { .leaf 0x105c4 : { KEEP(*(.leaf)) } :none }\n',encoding='ascii')
        for mode in ('c','cpp'):
            for neg in (False,True):
                label=mode+('_eq5' if neg else ''); obj=d/(label+'.o'); image=d/(label+'.elf')
                cc=[CLANG,*profiles[mode],'-Dleaf='+NAME,'-nostdinc']+(['-DNEGATIVE'] if neg else [])+['-c',src,'-o',obj]
                c=run_cmd(cc,d,env); need(src.read_bytes()==data['candidate'],'snapshot changed')
                ob=obj.read_bytes(); oe=inspect(ob,1)
                if neg: rejected(lambda:validate(oe,ref,1),'leaf bytes differ')
                else: validate(oe,ref,1)
                link=run_cmd([LD,'--no-relax','-T',layout,'-e',NAME,'-o',image,obj],d,env)
                need(obj.read_bytes()==ob,'object changed during link')
                ie=inspect(image.read_bytes(),2)
                if neg: rejected(lambda:validate(ie,ref,2),'leaf bytes differ')
                else: validate(ie,ref,2)
                leaf=next(s for s in oe['sections'] if s['name']=='.leaf')
                if not neg:
                    bad=bytearray(ob); bad[leaf['offset']]^=1
                    rejected(lambda:validate(inspect(bad,1),ref,1),'leaf bytes differ')
                    other=bytearray(ob); comment=next(s for s in oe['sections'] if s['name']=='.comment'); other[comment['offset']+1]^=1
                    rejected(lambda:validate(inspect(other,1),ref,1),'whole ELF bytes differ')
                    corrupt=d/(mode+'-corrupt.o'); corrupt.write_bytes(bad)
                    corrupt_image=d/(mode+'-corrupt.elf')
                    run_cmd([LD,'--no-relax','-T',layout,'-e',NAME,'-o',corrupt_image,corrupt],d,env)
                    rejected(lambda:validate(inspect(corrupt_image.read_bytes(),2),ref,2),'leaf bytes differ')
                    wrong=d/'wrong.ld'; wrong.write_text('PHDRS { none PT_NULL; } SECTIONS { .leaf 0x105c6 : { KEEP(*(.leaf)) } :none }',encoding='ascii')
                    misplaced=d/(mode+'-wrong.elf')
                    run_cmd([LD,'--no-relax','-T',wrong,'-e',NAME,'-o',misplaced,obj],d,env)
                    rejected(lambda:validate(inspect(misplaced.read_bytes(),2),ref,2),'entry address')
                    missing=d/(mode+'-missing.o')
                    run_cmd([CLANG,*profiles[mode],'-Dleaf=missing_leaf','-nostdinc','-c',src,'-o',missing],d,env)
                    rejected(lambda:validate(inspect(missing.read_bytes(),1),ref,1),'leaf symbol')
                    missing_image=d/(mode+'-missing.elf')
                    run_cmd([LD,'--no-relax','-T',layout,'-e','missing_leaf','-o',missing_image,missing],d,env)
                    rejected(lambda:validate(inspect(missing_image.read_bytes(),2),ref,2),'leaf symbol')
                    bad=bytearray(image.read_bytes()); h=struct.unpack_from('<16sHHIIIIIHHHHHH',bad); ls=next(s for s in ie['sections'] if s['name']=='.leaf'); struct.pack_into('<I',bad,h[6]+40*ls['index']+12,ADDR+2)
                    rejected(lambda:validate(inspect(bad,2),ref,2),'leaf metadata')
                    bad=bytearray(ob); st=next(s for s in oe['sections'] if s['type']==2); sym=next(s for s in oe['symbols'] if s['name']==NAME); struct.pack_into('<I',bad,st['offset']+16*sym['index'],0)
                    rejected(lambda:validate(inspect(bad,1),ref,1),'leaf symbol')
                result['cases'][label]=dict(compile=c,link=link,object=oe,linked=ie,negative=neg,controls=(['eq5 rejected in object and linked ELF'] if neg else ['raw leaf corruption rejected before and after link','non-leaf object byte corruption rejected','real wrong placement rejected','real missing symbol object and link rejected','mutated section placement and symbol rejected']))
        # Fresh whole-owner comparison is observational, not a replacement or link of it.
        original=d/'owner.c'; original.write_bytes(data['owner'])
        result['owner_objects']={}
        for mode in ('c','cpp'):
            out=d/('owner-'+mode+'.o')
            command=run_cmd([CLANG,*profiles[mode],'-c',original,'-o',out],d,env)
            need(original.read_bytes()==data['owner'],'owner snapshot changed')
            raw=out.read_bytes(); e=inspect(raw,1)
            s,section=validate_owner(e,ref)
            h=struct.unpack_from('<16sHHIIIIIHHHHHH',raw)
            st=next(x for x in e['sections'] if x['index']==s['table'])
            controls={}
            for label,offset,value,reason in (
                ('byte',section['offset'],raw[section['offset']]^1,'owner target bytes differ'),
                ('section_flags',h[6]+40*section['index']+8,3,'owner target section metadata'),
                ('symbol_info',st['offset']+16*s['index']+12,0x02,'owner target symbol metadata')):
                bad=bytearray(raw)
                if label=='section_flags': struct.pack_into('<I',bad,offset,value)
                else: bad[offset]=value
                controls[label]=rejected(lambda:validate_owner(inspect(bad,1),ref),reason)
            result['owner_objects'][mode]=dict(compile=command,object=e,target_symbol=s,target_section=section['name'],
                target_section_relocations=[r for r in e['relocations'] if r['section'] in ('.rela'+section['name'],'.rel'+section['name'])],controls=controls)
        need(src.read_bytes()==data['candidate'],'snapshot changed')
    need(snapshot()==data,'inputs changed')
    result['checks_passed']=True
    return result

def main():
    try: r=run()
    except Exception as e: r=dict(status='INCOMPLETE_FAIL_CLOSED',passed=False,checks_passed=False,error=type(e).__name__+': '+str(e))
    print(json.dumps(r,indent=2)); return 1
if __name__=='__main__': sys.exit(main())
