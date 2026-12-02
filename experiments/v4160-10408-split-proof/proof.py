#!/usr/bin/env python3
"""Offline, unit-only split experiment. Never executes target code."""
import argparse, collections, hashlib, json, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/'src/native/receive/state_leaf_reads.c'
REF = ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PARSER = ROOT/'experiments/v4160-seven-leaf-aggregate/run-normal/tree/src/native/tx_candidate/postpass/elf32.py'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
OLD = b'''REGION void tsl9_state_leaf_entry_10408(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlbu a0, 82(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW = b'ENTRY int tsl9_state_leaf_entry_10408(void);'
LEAF = b'''#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char witness __attribute__((visibility("hidden")));
__attribute__((section(".text.tsl9_state_leaf_entry_10408"),used))
int tsl9_state_leaf_entry_10408(void) { return witness; }
#ifdef __cplusplus
}
#endif
'''
SEC = '.text.tsl9_state_leaf_entry_10408'

def check(v, msg):
    if not v: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def check_leaf_source(raw):
    check(sha(raw)=='6534150d1f4f623a3bab2e31650cb8a1033bdfcbfa912b983206e048fee8b776','leaf source identity')
def transform(raw):
    check(sha(raw)=='28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487','source hash')
    check(raw.count(OLD)==1,'unique exact asm block')
    return raw.replace(OLD,NEW,1)
def sym(s, e):
    i=s['index']
    if i in (0, 0xfff1, 0xfff2): owner=i  # SHN_UNDEF, SHN_ABS, SHN_COMMON
    elif i==0xffff: raise ValueError('unsupported SHN_XINDEX')
    elif 0xff00<=i<=0xffff: raise ValueError('unsupported reserved symbol index')
    else:
        check(0<i<len(e.sections),'symbol section index out of range')
        owner=e.sections[i]['name']
    return (s['name'],s['value'],s['size'],s['info'],s['other'],owner)
def inventory(e):
    check(e.kind==1,'ET_REL')
    alloc=[s for s in e.sections if s['flags'] & 2]
    check(len({s['name'] for s in e.sections})==len(e.sections),'duplicate section names')
    sections={s['name']:(s['type'],s['flags'],s['address'],s['size'],s['alignment'],s['entry_size'],None if s['type']==8 else e.data(s).hex()) for s in alloc}
    funcs=collections.Counter(sym(s,e) for s in e.symbols if s['info']&15==2)
    targets={sym(r['symbol'],e) for r in e.relocations}
    counts=collections.Counter(sym(s,e) for s in e.symbols)
    check(all(counts[t]==1 for t in targets),'ambiguous relocation target identity')
    reloc=collections.Counter((r['owner'],r['offset'],r['type'],r['addend'],sym(r['symbol'],e)) for r in e.relocations)
    return sections,funcs,reloc

def compare(a,b):
    sa,fa,ra=inventory(a); sb,fb,rb=inventory(b)
    check(sa.pop(SEC,None)==(1,6,0,6,2,0,'03c521058280'),'original leaf section')
    check(SEC not in sb,'derived leaf remains')
    check(sa==sb,'nonleaf alloc section mismatch')
    check(len(sa)==45,'nonleaf alloc section count')
    wanted=('tsl9_state_leaf_entry_10408',0,6,18,0,SEC)
    check(fa-fb==collections.Counter([wanted]) and not fb-fa,'function symbol delta')
    check(ra==rb and all(r[0]!=SEC for r in ra),'relocation owner/target mismatch')
    check(sum(ra.values())==20,'relocation count')
    return {'nonleaf_alloc_sections':len(sa),'functions_original':sum(fa.values()),'relocations':sum(ra.values())}

def check_leaf(e):
    s,f,r=inventory(e)
    check(set(s)=={'.text', SEC},'leaf unexpected alloc section')
    check(s.get('.text')==(1,6,0,0,2,0,''),'leaf .text section')
    check(s.get(SEC)==(1,6,0,10,2,0,'37050000034505008280'),'leaf section bytes')
    check(f==collections.Counter([('tsl9_state_leaf_entry_10408',0,10,18,0,SEC)]),'leaf function')
    w=('witness',0,0,16,2,0); null=('',0,0,0,0,0)
    expected=collections.Counter([(SEC,0,26,0,w),(SEC,0,51,0,null),(SEC,4,27,0,w),(SEC,4,51,0,null)])
    check(r==expected,'leaf relocation identity')

def main():
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); p.add_argument('--ndk-bin',type=Path,default=TOOLS); a=p.parse_args()
    out=a.out.resolve(); check(out.is_relative_to(HERE) and out!=HERE and not out.exists(),'new experiment-local output required')
    check_leaf_source(LEAF)
    raw=SOURCE.read_bytes(); derived=transform(raw); ref=REF.read_bytes(); check(len(ref)==76800 and sha(ref)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','reference identity')
    check(ref[0x10408-0x8000:0x1040e-0x8000].hex()=='03c521058280','reference leaf')
    check(ref[0x139aa-0x8000:0x139ae-0x8000].hex()=='efc0ffa5','reference caller')
    parser=PARSER.read_bytes(); check(sha(parser)=='00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141','parser hash'); ns={}; exec(compile(parser,str(PARSER),'exec'),ns); ELF=ns['ELF']
    out.mkdir(); (out/'original.c').write_bytes(raw); (out/'derived.c').write_bytes(derived); (out/'leaf.c').write_bytes(LEAF)
    clang=a.ndk_bin/('clang.exe' if os.name=='nt' else 'clang')
    def run(args):
        r=subprocess.run(list(map(str,args)),capture_output=True,text=True); check(r.returncode==0,repr(args)+'\n'+r.stderr); return r.stdout+r.stderr
    version=run([clang,'--version']); results={}; commands=[]
    for lang,std in [('c','c11'),('c++','c++17')]:
        objs=[]
        for source in ('original','derived','leaf'):
            obj=out/(lang.replace('+','p')+'-'+source+'.o')
            cmd=[clang,'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-Oz','-fno-pic','-msmall-data-limit=8','-ffunction-sections','-fdata-sections','-c',out/(source+'.c'),'-o',obj]
            commands.append(list(map(str,cmd))); run(cmd); objs.append(ELF(obj))
        results[lang]=compare(*objs[:2]); check_leaf(objs[2])
    report={'source_sha256':sha(raw),'derived_sha256':sha(derived),'leaf_sha256':sha(LEAF),'reference_sha256':sha(ref),'parser_sha256':sha(parser),'proof_sha256':sha(Path(__file__).read_bytes()),'python':sys.version,'python_optimize':sys.flags.optimize,'clang':version,'commands':commands,'results':results,'scope':'unit ET_REL only; no caller or aggregate transformation, linking, image or runtime claim'}
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8'); print(json.dumps(results,indent=2))
if __name__=='__main__': main()
