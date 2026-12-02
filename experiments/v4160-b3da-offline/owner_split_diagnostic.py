#!/usr/bin/env python3
"""B3DA owner split diagnostics, not an integrated firmware build."""
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path
import verify_compiled as v

ROOT=v.ROOT
BASELINE=Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')
OWNER=ROOT/'src/native/receive/state_leaf_reads.c'
MANIFEST=ROOT/'src/source-build-manifest.json'
LEAF=v.HERE/'candidate.c'
PARSER=ROOT/'src/native/tx_candidate/postpass/elf32.py'
PINS={OWNER:'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
      MANIFEST:'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
      LEAF:'3534303f2a9db66f46f92d7644e6f141b8d4832ab2a9fffe95967e4d35de8d27',
      PARSER:'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'}
NAME='tsl9_state_leaf_entry_b3da'
BLOCK=b'''REGION void tsl9_state_leaf_entry_b3da(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x20001\\n.option pop\\n");
    a0 = *(volatile uint16_t *)(uintptr_t)(a0 - 1252u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}
'''


def need(ok,message):
    if not ok: raise ValueError(message)
def sha(data): return hashlib.sha256(data).hexdigest()
def command(args):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=120)
    need(p.returncode==0,'command failed: '+p.stderr[:1500])


def sections(elf):
    ignored={0,2,3,4,9,0x6fff4c03}; result={}
    for s in elf.sections:
        if s['type'] in ignored or s['name']=='.text.'+NAME: continue
        need(s['name'] not in result,'duplicate section '+s['name'])
        result[s['name']]=(s['type'],s['flags'],s['size'],s['alignment'],elf.data(s).hex())
    return result


def experiment():
    snapshot={p:p.read_bytes() for p in PINS}
    for p,expected in PINS.items(): need(sha(snapshot[p])==expected,'input pin '+str(p))
    for name,digest in v.PINS.items(): need(sha((v.TOOL/name).read_bytes())==digest,'tool pin '+name)
    need(sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'image pin')
    need(snapshot[OWNER].count(BLOCK)==1,'owner anchor')
    profiles=json.loads(snapshot[MANIFEST])['code_profiles']['queue-consumer-a0-a5']
    ELF=runpy.run_path(str(PARSER))['ELF']; original=snapshot[OWNER]
    split=original.replace(BLOCK,b'',1)
    need(snapshot[LEAF].count(b'tsl9_b3da(void)')==1,'leaf rename anchor')
    source=snapshot[LEAF].replace(b'tsl9_b3da(void)',NAME.encode()+b'(void)')
    cases={}
    with tempfile.TemporaryDirectory(prefix='tsl9-b3da-owner-') as td:
        d=Path(td); layout=d/'link.ld'
        layout.write_text('SECTIONS { .text.tsl9_b3da 0xb3da : { *(.text.tsl9_b3da) } /DISCARD/ : { *(.comment) *(.riscv.attributes) *(.llvm_addrsig) } }',encoding='ascii')
        for mode in ('c','cpp'):
            objects={}
            for tag,content in (('original',original),('split',split),('leaf',source),('leaf_manifest',source)):
                src=d/(mode+'-'+tag+'.c'); out=d/(mode+'-'+tag+'.o'); src.write_bytes(content)
                args=[v.TOOL/'clang.exe',*profiles[mode]]
                if tag=='leaf': args+=['-fpic','-nostdinc']
                if tag=='leaf_manifest': args+=['-nostdinc']
                command([*args,'-c',src,'-o',out]); objects[tag]=out
            a,b,c=(ELF(objects[x]) for x in ('original','split','leaf'))
            target='.text.'+NAME
            need(target in a.byname and target not in b.byname and a.byname[target]['size']==10,'owner target section')
            need(sections(a)==sections(b),'other section projection')
            for obj,count in ((a,1),(b,0),(c,1)):
                need(len([s for s in obj.symbols if s['name']==NAME and s['index']!=0])==count,'target symbol count')
            outputs={}
            for tag in ('leaf','leaf_manifest'):
                output=d/(mode+'-'+tag+'.elf')
                command([v.TOOL/'ld.lld.exe','--no-undefined','--no-relax','-T',layout,
                         '--defsym','tsl9_b3da_data=0x2000bef6',objects[tag],'-o',output])
                elf=ELF(output); outputs[tag]=elf.data(elf.byname[v.SECTION])
            need(outputs['leaf']==v.EXPECTED,'PIC candidate bytes')
            saved=BASELINE/mode/'state-leaf-reads'/'unit.o'; saved_bytes=saved.read_bytes(); saved_elf=ELF(saved)
            need(target in saved_elf.byname and sections(saved_elf)==sections(a) and
                 saved_elf.data(saved_elf.byname[target])==a.data(a.byname[target]),'saved owner projection')
            need(saved.read_bytes()==saved_bytes,'saved owner changed')
            cases[mode]={'original_matches_saved_object_bytes':saved_bytes==objects['original'].read_bytes(),
                         'original_matches_saved_section_projection':True,'other_section_projection_equal':True,
                         'other_section_count':len(sections(a)),
                         'original_target_unplaced_bytes':a.data(a.byname[target]).hex(),
                         'candidate_placed_bytes':outputs['leaf'].hex(),
                         'manifest_only_placed_bytes':outputs['leaf_manifest'].hex(),
                         'manifest_only_matches_original':outputs['leaf_manifest']==v.EXPECTED,
                         'extra_leaf_fpic':True}
        need(all(p.read_bytes()==raw for p,raw in snapshot.items()) and
             sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'inputs changed')
        for name,digest in v.PINS.items(): need(sha((v.TOOL/name).read_bytes())==digest,'tool changed '+name)
    return {'passed':False,'isolated_checks_passed':True,'cases':cases,
            'limitations':['separate objects, not integrated into aggregate',
                           'candidate adds -fpic to manifest flags',
                           'only selected section projection checked, not all metadata or ABI',
                           'numeric address witness; no physical RAM or device evidence',
                           'compiler dependencies and saved baseline provenance incomplete']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
