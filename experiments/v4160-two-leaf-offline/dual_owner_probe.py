#!/usr/bin/env python3
"""Split AB72 and B3DA together from their one real owner; isolated ET_REL only."""
import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/v4160-b3da-offline'))
import owner_split_diagnostic as owner
import verify_compiled as v

AB_NAME='tsl9_state_leaf_entry_ab72'
AB_BLOCK=b'''REGION void tsl9_state_leaf_entry_ab72(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x20001\\n.option pop\\n");
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + 885u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}
'''
B_NAME=owner.NAME
AB_LEAF=ROOT/'experiments/v4160-ab72-offline/candidate.c'
AB_SHA='26caae1cea00748d8a7afbef4d06757df41d0a2bf86b8b67c2d096da5aa4c9de'
NAMES=(AB_NAME,B_NAME)
ORIGINAL_SECTIONS=tuple('.text.'+n for n in NAMES)
LEAF_SECTIONS=('.text.tsl9_ab72','.text.tsl9_b3da')
TARGET_BYTES=(bytes.fromhex('17150020034555378280'),bytes.fromhex('171500200355c5b18280'))


def need(condition,message):
    if not condition: raise ValueError(message)


def split_source(source):
    for block in (AB_BLOCK,owner.BLOCK):
        need(source.count(block)==1,'owner block multiplicity')
    return source.replace(AB_BLOCK,b'',1).replace(owner.BLOCK,b'',1)


def definitions(elf,name):
    return [s for s in elf.symbols if s['name']==name and s['index']!=0]


def verify_symbols(original,split,combined):
    for name,old_section,new_section in zip(NAMES,ORIGINAL_SECTIONS,LEAF_SECTIONS):
        old=definitions(original,name); new=definitions(combined,name)
        need(len(old)==1 and not definitions(split,name), 'owner definition '+name)
        need(len(new)==1,'combined definition '+name)
        for elf,sym,section in ((original,old[0],old_section),(combined,new[0],new_section)):
            need(sym['info']>>4==1 and sym['info']&15==2 and sym['value']==0 and
                 sym['index']==elf.byname[section]['index'], 'symbol binding '+name)


def projection(elf):
    out={}
    for s in elf.sections:
        if s['type'] in (0,2,3,4,9,0x6fff4c03) or s['name'] in ORIGINAL_SECTIONS: continue
        need(s['name'] not in out,'duplicate section '+s['name'])
        out[s['name']]=(s['type'],s['flags'],s['size'],s['alignment'],elf.data(s))
    return out


def command(args,success=True):
    result=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=120)
    need((result.returncode==0)==success,'unexpected command result: '+result.stderr[:1500])
    return result


def experiment():
    pins=dict(owner.PINS); pins[AB_LEAF]=AB_SHA
    snapshot={p:p.read_bytes() for p in pins}
    for path,digest in pins.items(): need(hashlib.sha256(snapshot[path]).hexdigest()==digest,'input pin '+str(path))
    for name,digest in v.PINS.items(): need(owner.sha((v.TOOL/name).read_bytes())==digest,'tool pin '+name)
    image_bytes=v.IMAGE.read_bytes()
    need(owner.sha(image_bytes)==v.verify.IMAGE_SHA256,'image pin')
    for pc,expected in zip((0xab72,0xb3da),TARGET_BYTES):
        need(image_bytes[pc-0x8000:pc-0x8000+len(expected)]==expected,'original BIN target')
    source=snapshot[owner.OWNER]; split=split_source(source)
    need(snapshot[AB_LEAF].count(b'tsl9_ab72(void)')==1 and
         snapshot[owner.LEAF].count(b'tsl9_b3da(void)')==1,'leaf rename anchors')
    sources=[snapshot[AB_LEAF].replace(b'tsl9_ab72(void)',AB_NAME.encode()+b'(void)'),
             snapshot[owner.LEAF].replace(b'tsl9_b3da(void)',B_NAME.encode()+b'(void)')]
    manifest=json.loads(snapshot[owner.MANIFEST]); profiles=manifest['code_profiles']['queue-consumer-a0-a5']
    ELF=runpy.run_path(str(owner.PARSER))['ELF']; cases={}
    with tempfile.TemporaryDirectory(prefix='tsl9-dual-owner-') as td:
        work=Path(td)
        script=work/'layout.ld'
        script.write_text('SECTIONS { .text.tsl9_ab72 0xab72 : { *(.text.tsl9_ab72) } '
                          '.text.tsl9_b3da 0xb3da : { *(.text.tsl9_b3da) } '
                          '/DISCARD/ : { *(.comment) *(.riscv.attributes) *(.llvm_addrsig) } }',encoding='ascii')
        for mode in ('c','cpp'):
            objects={}
            for label,content in (('original',source),('split',split),('ab',sources[0]),('b',sources[1])):
                src=work/(mode+'-'+label+'.c'); obj=work/(mode+'-'+label+'.o'); src.write_bytes(content)
                extra=['-fpic','-nostdinc'] if label in ('ab','b') else []
                command([v.TOOL/'clang.exe',*profiles[mode],*extra,'-c',src,'-o',obj]); objects[label]=obj
            original,split_elf=ELF(objects['original']),ELF(objects['split'])
            need(projection(original)==projection(split_elf),'non-target owner projection')
            for section,expected in zip(ORIGINAL_SECTIONS,TARGET_BYTES):
                need(section in original.byname and section not in split_elf.byname and
                     original.data(original.byname[section])==expected,'original target '+section)
            combined=work/(mode+'-combined.o')
            args=[v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',objects['split'],objects['ab'],objects['b']]
            command([*args,'-o',combined]); aggregate=ELF(combined)
            verify_symbols(original,split_elf,aggregate)
            for section,external in zip(LEAF_SECTIONS,('tsl9_ab72_data','tsl9_b3da_data')):
                need(section in aggregate.byname,'leaf section '+section)
                rows=[(r['offset'],r['type'],r['addend'],r['symbol']['name'])
                      for r in aggregate.relocations if r['owner']==section]
                need(rows==[(0,23,0,external),(4,24,0,'.Lpcrel_hi0')],'leaf relocation '+section)
                lo=[r for r in aggregate.relocations if r['owner']==section and r['offset']==4][0]['symbol']
                need(lo['index']==aggregate.byname[section]['index'] and lo['value']==0,'leaf LO anchor')
            image=work/(mode+'-leaves.elf')
            finalargs=[v.TOOL/'ld.lld.exe','--no-undefined','--no-relax','-T',script,
                       '--defsym=tsl9_ab72_data=0x2000bee7','--defsym=tsl9_b3da_data=0x2000bef6']
            command([*finalargs,objects['ab'],objects['b'],'-o',image])
            placed=ELF(image)
            for section,expected,pc in zip(LEAF_SECTIONS,TARGET_BYTES,(0xab72,0xb3da)):
                need(placed.byname[section]['address']==pc and placed.data(placed.byname[section])==expected,'placed leaf')
            for witness,section,expected,wrong in (
                    ('tsl9_ab72_data',LEAF_SECTIONS[0],TARGET_BYTES[0],0x2000bee8),
                    ('tsl9_b3da_data',LEAF_SECTIONS[1],TARGET_BYTES[1],0x2000bef8)):
                wrong_args=[('--defsym='+witness+'='+hex(wrong)) if
                            str(x).startswith('--defsym='+witness+'=') else x for x in finalargs]
                wrong_image=work/(mode+'-wrong.elf')
                command([*wrong_args,objects['ab'],objects['b'],'-o',wrong_image])
                bad=ELF(wrong_image)
                need(bad.data(bad.byname[section])!=expected,'wrong witness control '+witness)
            for omitted,name in (('ab',AB_NAME),('b',B_NAME)):
                out=work/(mode+'-missing.o')
                command([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',objects['split'],
                         objects['b' if omitted=='ab' else 'ab'],'-o',out])
                need(not definitions(ELF(out),name),'missing leaf control '+name)
            for label,name in (('ab',AB_NAME),('b',B_NAME)):
                result=command([*args,objects[label],'-o',work/(mode+'-duplicate.o')],False)
                need('duplicate symbol: '+name in result.stderr,'duplicate leaf control '+name)
                result=command([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',
                                objects['original'],objects[label],'-o',work/(mode+'-unsplit.o')],False)
                need('duplicate symbol: '+name in result.stderr,'unsplit owner control '+name)
            cases[mode]={'other_section_count':len(projection(original)),
                         'non_target_section_projection_equal':True,'combined_defined_targets':list(NAMES),
                         'combined_input_count':3,'placed_leaf_bytes':[x.hex() for x in TARGET_BYTES],
                         'missing_and_duplicate_leaf_controls_passed':True,'unsplit_owner_controls_passed':True,
                         'wrong_witness_controls_passed':True,
                         'leaf_relocations_checked':True,'original_bin_targets_checked':True}
    need(all(p.read_bytes()==data for p,data in snapshot.items()) and
         owner.sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'inputs changed')
    for name,digest in v.PINS.items(): need(owner.sha((v.TOOL/name).read_bytes())==digest,'tool changed '+name)
    return {'passed':False,'isolated_checks_passed':True,'cases':cases,
            'limitations':['owner plus two leaves only; not a complete aggregate or full graph',
              'RAM addresses are numerical witnesses, not physical evidence',
              'candidate leaves add -fpic -nostdinc to stock manifest profile',
              'toolchain dependency closure and ABI not fully verified; no device execution']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
