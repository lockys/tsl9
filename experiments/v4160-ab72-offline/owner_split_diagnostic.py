#!/usr/bin/env python3
"""Compile real AB72 owner with and without its old definition; offline survey."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import verify_compiled as v

ROOT=v.ROOT
BASELINE=Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')
OWNER=ROOT/'src/native/receive/state_leaf_reads.c'
MANIFEST=ROOT/'src/source-build-manifest.json'
LEAF=v.HERE/'candidate.c'
PARSER=ROOT/'src/native/tx_candidate/postpass/elf32.py'
PINS={OWNER:'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
      MANIFEST:'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
      LEAF:'26caae1cea00748d8a7afbef4d06757df41d0a2bf86b8b67c2d096da5aa4c9de',
      PARSER:'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'}
NAME='tsl9_state_leaf_entry_ab72'
BLOCK=b'''REGION void tsl9_state_leaf_entry_ab72(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x20001\\n.option pop\\n");
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + 885u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}
'''

def need(value,message):
    if not value: raise ValueError(message)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def command(args):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=120)
    need(p.returncode==0,'command failed: '+p.stderr[:1500])

def sections(elf):
    ignored={0,2,3,4,9,0x6fff4c03}
    result={}
    for s in elf.sections:
        if s['type'] in ignored or s['name']=='.text.'+NAME: continue
        name=s['name']
        need(name not in result,'duplicate section '+name)
        result[name]=(s['type'],s['flags'],s['size'],s['alignment'],elf.data(s).hex())
    return result

def main():
    snapshot={p:p.read_bytes() for p in PINS}
    for p,expected in PINS.items(): need(sha(snapshot[p])==expected,'input pin '+str(p))
    for name,digest in v.PINS.items(): need(sha((v.TOOL/name).read_bytes())==digest,'tool pin '+name)
    need(sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'BIN pin')
    need(snapshot[OWNER].count(BLOCK)==1,'owner anchor')
    manifest=json.loads(snapshot[MANIFEST]); profiles=manifest['code_profiles']['queue-consumer-a0-a5']
    elf_class=runpy.run_path(str(PARSER))['ELF']
    original=snapshot[OWNER]; split=original.replace(BLOCK,b'',1)
    source=snapshot[LEAF].replace(b'tsl9_ab72(void)',NAME.encode()+b'(void)')
    need(source!=snapshot[LEAF],'leaf rename anchor')
    cases={}
    with tempfile.TemporaryDirectory(prefix='tsl9-ab72-owner-') as td:
        d=Path(td)
        layout=d/'link.ld'
        layout.write_text('SECTIONS { .text.tsl9_ab72 0xab72 : { *(.text.tsl9_ab72) } /DISCARD/ : { *(.comment) *(.riscv.attributes) *(.llvm_addrsig) } }',encoding='ascii')
        for mode in ('c','cpp'):
            objects={}
            for tag,content in (('original',original),('split',split),('leaf',source),('leaf_manifest',source)):
                src=d/(mode+'-'+tag+'.c'); out=d/(mode+'-'+tag+'.o'); src.write_bytes(content)
                args=[v.TOOL/'clang.exe',*profiles[mode]]
                if tag=='leaf': args+=['-fpic','-nostdinc']
                if tag=='leaf_manifest': args+=['-nostdinc']
                command([*args,'-c',src,'-o',out]); objects[tag]=out
            a,b,c=(elf_class(objects[x]) for x in ('original','split','leaf'))
            target='.text.'+NAME
            need(target in a.byname and target not in b.byname, 'owner target section')
            need(a.byname[target]['size']==10,'original target size')
            # All selected non-metadata section bytes and selected attributes, not whole object identity.
            need(sections(a)==sections(b),'other sections changed')
            owner_syms=[s for s in a.symbols if s['name']==NAME and s['index']!=0]
            split_syms=[s for s in b.symbols if s['name']==NAME and s['index']!=0]
            leaf_syms=[s for s in c.symbols if s['name']==NAME and s['index']!=0]
            need(len(owner_syms)==1 and not split_syms and len(leaf_syms)==1, 'target symbol inventory')
            linked=d/(mode+'-leaf.elf')
            command([v.TOOL/'ld.lld.exe','--no-undefined','--no-relax','-T',layout,
                     '--defsym','tsl9_ab72_data=0x2000bee7',objects['leaf'],'-o',linked])
            final=elf_class(linked); output=final.data(final.byname['.text.tsl9_ab72'])
            need(output==v.EXPECTED,'placed candidate bytes')
            manifest_linked=d/(mode+'-manifest-leaf.elf')
            command([v.TOOL/'ld.lld.exe','--no-undefined','--no-relax','-T',layout,
                     '--defsym','tsl9_ab72_data=0x2000bee7',objects['leaf_manifest'],'-o',manifest_linked])
            mf=elf_class(manifest_linked)
            manifest_bytes=mf.data(mf.byname['.text.tsl9_ab72'])
            saved=BASELINE/mode/'state-leaf-reads'/'unit.o'
            need(saved.is_file(),'saved owner missing')
            saved_bytes=saved.read_bytes(); saved_elf=elf_class(saved)
            need(target in saved_elf.byname and sections(saved_elf)==sections(a) and
                 saved_elf.data(saved_elf.byname[target])==a.data(a.byname[target]),
                 'saved owner section projection differs')
            need(saved.read_bytes()==saved_bytes,'saved owner changed')
            cases[mode]={'original_matches_saved_object_bytes':saved_bytes==objects['original'].read_bytes(),
                         'original_matches_saved_section_projection':True,
                         'other_section_projection_equal':True,'other_section_count':len(sections(a)),
                         'original_target_unplaced_bytes':a.data(a.byname[target]).hex(),
                         'candidate_placed_bytes':output.hex(),
                         'manifest_only_placed_bytes':manifest_bytes.hex(),
                         'manifest_only_matches_original':manifest_bytes==v.EXPECTED,
                         'owner_original_size':owner_syms[0]['size'],
                         'leaf_symbol_size':leaf_syms[0]['size'],'extra_leaf_fpic':True}
        need(all(p.read_bytes()==raw for p,raw in snapshot.items()) and
             sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'inputs changed')
        for name,digest in v.PINS.items(): need(sha((v.TOOL/name).read_bytes())==digest,'tool changed '+name)
    return {'passed':False,'isolated_checks_passed':True,'cases':cases,
            'limitations':['owner and candidate built separately; not integrated into aggregate',
                           'candidate adds -fpic to manifest flags',
                           'only selected section projection checked; metadata and ABI not fully compared',
                           'data address numeric witness; no physical RAM or device validation',
                           'compiler dependency closure and saved baseline provenance not fully pinned']}

if __name__=='__main__':
    try: print(json.dumps(main(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e: print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
