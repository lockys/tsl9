#!/usr/bin/env python3
"""Offline compiler experiment; generated RISC-V code is never executed."""
import hashlib, json, os, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PINS = {'model.c':'71b8a7ca93184a48926c5b1d2f279ef0df57e03aab5bdac3960c3c3e3a524f1b', 'control.c':'9660ca2dd42c52caa83c44c1e7fad5bce4aadcaac56faa8331f881ac22beb675'}
ROWS = [('lbu',15,40),('lbu',14,41),('addi4spn',12,36),('slli',15,8),('slli',14,16),('add',15,14),('lbu',14,39),('li',11,5),('li',10,1),('add',15,14),('lbu',14,42),('slli',14,24),('add',15,14),('swsp',15,52),('lbu',14,45),('lbu',15,44),('slli',14,16),('slli',15,8),('add',15,14),('lbu',14,43),('add',15,14),('lbu',14,46),('slli',14,24),('add',15,14),('swsp',15,56)]
def need(x, msg):
    if not x: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def check_source(name, b): need(sha(b)==PINS[name], 'source identity '+name)
def reference(b):
    need(len(b)==76800 and sha(b)==SHA, 'reference full SHA/size')
    code=b[0x145a0-0x8000:0x145e2-0x8000]
    need(len(code)==66, 'reference bounds')
    pc=0x145a0; ledger=[]
    for kind,reg,arg in ROWS:
        off=pc-0x145a0; h=int.from_bytes(code[off:off+2],'little'); n=4 if h&3==3 else 2
        need(off+n<=len(code),'truncated reference instruction')
        w=int.from_bytes(code[off:off+n],'little')
        if kind=='lbu': ok=n==4 and w&127==3 and (w>>12)&7==4 and (w>>15)&31==2 and (w>>7)&31==reg and w>>20==arg
        elif kind=='addi4spn': ok=n==2 and h&0xe003==0 and 8+((h>>2)&7)==reg and (((h>>7)&15)<<6 | ((h>>11)&3)<<4 | ((h>>5)&1)<<3 | ((h>>6)&1)<<2)==arg
        elif kind=='slli': ok=n==2 and h&0xe003==2 and (h>>7)&31==reg and (((h>>12)&1)<<5 | (h>>2)&31)==arg
        elif kind=='add': ok=n==2 and h&0xf003==0x9002 and (h>>7)&31==reg and (h>>2)&31==arg
        elif kind=='li': ok=n==2 and h&0xe003==0x4001 and (h>>7)&31==reg and (((h>>12)&1)<<5 | (h>>2)&31)==arg
        else: ok=n==2 and h&0xe003==0xc002 and (h>>2)&31==reg and (((h>>9)&15)<<2 | ((h>>7)&3)<<6)==arg
        need(ok, 'decode at %x'%pc)
        ledger.append({'pc':hex(pc),'bytes':code[off:off+n].hex(),'kind':kind,'reg':reg,'arg':arg}); pc+=n
    need(pc==0x145e2,'reference end'); return code,ledger

def section(data, etype):
    need(len(data)>=52,'ELF header truncated')
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',data)
    need(h[0][:7]==b'\x7fELF\x01\x01\x01' and h[1]==etype and h[2]==243 and h[3]==1,'ELF must be little-endian RV32 with expected type')
    need(h[8]==52 and h[11]==40 and 0<h[12] and h[13]<h[12] and h[6]+h[12]*40<=len(data),'ELF section table')
    ss=[struct.unpack_from('<10I',data,h[6]+40*i) for i in range(h[12])]
    names=ss[h[13]]; need(names[1]==3 and names[4]+names[5]<=len(data),'ELF string table')
    strings=data[names[4]:names[4]+names[5]]
    found=[]
    for s in ss:
        need(s[0]<len(strings) and b'\0' in strings[s[0]:], 'ELF section name')
        if strings[s[0]:].split(b'\0',1)[0]==b'.text': found.append(s)
    need(len(found)==1,'unique .text'); s=found[0]
    need(s[1]==1 and s[2]&6==6 and s[5]>0 and s[4]+s[5]<=len(data),'executable .text bounds')
    if etype==2: need(s[3]==0x10000,'linked non-in-place address')
    return data[s[4]:s[4]+s[5]]
def difference(a,b):
    i=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
    mismatches=sum(x!=y for x,y in zip(a,b)); extra=abs(len(a)-len(b))
    return {'equal':a==b,'reference_size':len(a),'generated_size':len(b),
            'overlap_mismatching_bytes':mismatches,'length_extra_bytes':extra,'total_differing_bytes':mismatches+extra,
            'first_difference':None if a==b else {'offset':i,'reference':a[i] if i<len(a) else None,'generated':b[i] if i<len(b) else None}}
def main():
    snapshots={n:(HERE/n).read_bytes() for n in PINS}
    for n,b in snapshots.items(): check_source(n,b)
    original=BIN.read_bytes(); ref,ledger=reference(original)
    tools=[TOOLS/'clang.exe',TOOLS/'ld.lld.exe']
    hashes={str(t):sha(t.read_bytes()) for t in tools}
    out=Path(tempfile.mkdtemp(prefix='v4160-145a0-codegen-'))
    cmds=[]
    def run(argv):
        argv=list(map(str,argv)); p=subprocess.run(argv,capture_output=True,text=True,timeout=60)
        cmds.append({'argv':argv,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
        need(p.returncode==0,'tool failed: '+repr(argv)+'\n'+p.stdout+p.stderr)
    for n,b in snapshots.items(): (out/n).write_bytes(b)
    script=out/'layout.ld'; script.write_text('ENTRY(continuation)\nSECTIONS { .text 0x10000 : { *(.text .text.*) } }\n')
    results=[]
    for lang,std in [('c','c11'),('c++','c++17')]:
        for name in ('model','control'):
            source=out/(name+'.c'); check_source(name+'.c',source.read_bytes())
            stem=lang.replace('+','p')+'-'+name; obj=out/(stem+'.o'); elf=out/(stem+'.elf')
            run([tools[0],'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-pic','-Oz','-c',source,'-o',obj])
            # Explicit entry avoids a fabricated external witness or target address.
            run([tools[1],'-T',script,'-e','continuation' if name=='model' else 'control','-o',elf,obj])
            case={'language':std,'model':name}
            for path,typ in ((obj,1),(elf,2)):
                payload=section(path.read_bytes(),typ); raw=out/(path.name+'.text.bin'); raw.write_bytes(payload)
                case['object' if typ==1 else 'linked']={'elf':str(path),'elf_sha256':sha(path.read_bytes()),'section':str(raw),'section_sha256':sha(payload),'comparison':difference(ref,payload)}
            results.append(case)
    for n,b in snapshots.items(): need((HERE/n).read_bytes()==b and (out/n).read_bytes()==b,'source changed '+n)
    need(BIN.read_bytes()==original,'reference changed')
    for t in tools: need(sha(t.read_bytes())==hashes[str(t)],'tool changed')
    report={'bounded_checks_passed':True,'passed':False,'reason':'non-in-place C codegen experiment; linked bytes are extracted only from the ET_EXEC section table, not validated as a mapping, symbol or loadable image; original continuation ABI and full firmware not proved', 'temporary_directory':str(out),'reference_bin':{'sha256':sha(original),'size':len(original)},'reference_range':{'start_address':'0x145a0','end_address_exclusive':'0x145e2','sha256':sha(ref),'size':len(ref)},'reference_ledger':ledger,'source_sha256':{n:sha(b) for n,b in snapshots.items()},'tool_sha256':hashes,'commands':cmds,'cases':results}
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':
    try: print(json.dumps(main(),indent=2))
    except Exception as e: print(json.dumps({'bounded_checks_passed':False,'passed':False,'error':str(e)}))
    sys.exit(1)
