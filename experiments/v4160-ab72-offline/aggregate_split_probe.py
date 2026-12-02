#!/usr/bin/env python3
"""AB72 candidate insertion into saved aggregate, without placement or execution."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import owner_split_diagnostic as owner

ROOT=owner.ROOT
sys.path.insert(0,str(ROOT/'experiments/v4160-105c4-real-object-contract-next'))
import aggregate_insert_probe as aggregate
import verify_compiled as v

COMPACT=ROOT/'src/compact-layout.json'
COMPACT_SHA='af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b'
NAME=owner.NAME
ORIGINAL_SECTION='.text.'+NAME
LEAF_SECTION='.text.tsl9_ab72'
ALIAS='tsl9_events_external_ab72'

def need(value,message):
    if not value: raise ValueError(message)

def run(args, success=True):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=120)
    need((p.returncode==0)==success,'unexpected link/compile result: '+p.stderr[:1500])
    return p

def alloc(elf):
    out={}
    for s in elf.sections:
        if not s['flags'] & 2: continue
        name='.target_ab72' if s['name'] in (ORIGINAL_SECTION,LEAF_SECTION) else s['name']
        need(name not in out,'duplicate allocated section '+name)
        out[name]=(s['type'],s['flags'],s['size'],s['alignment'],
                   None if s['type']==8 else elf.data(s).hex())
    return out

def definitions(elf,name):
    return [s for s in elf.symbols if s['name']==name and s['index'] not in (0,0xfff1)]

def check_target(elf,section):
    symbols=definitions(elf,NAME)
    need(len(symbols)==1,'target definitions')
    s=symbols[0]
    need(elf.sections[s['index']]['name']==section and s['value']==0 and s['size']==10 and
         s['info']==0x12 and s['other']==0,'target definition shape')
    return elf.function_bytes(s)

def check_alias(elf):
    target=definitions(elf,NAME); alias=definitions(elf,ALIAS)
    need(len(target)==len(alias)==1,'alias definitions')
    need((target[0]['index'],target[0]['value'])==(alias[0]['index'],alias[0]['value']),
         'alias binding')

def defined_globals(elf):
    """Narrow multiset of global/weak definitions with resolved owner names."""
    section_counts=Counter(s['name'] for s in elf.sections)
    need(len(elf.symbol_tables)==1,'expected one symbol table')
    need(section_counts['.target_ab72']==0 and
         section_counts[ORIGINAL_SECTION]+section_counts[LEAF_SECTION]==1,
         'ambiguous target section mapping')
    rows=[]
    for s in elf.symbols:
        if s['info'] >> 4 not in (1,2) or s['index']==0:
            continue
        index=s['index']
        if index>=0xff00:
            need(index in (0xfff1,0xfff2),'unsupported reserved symbol section')
            section='<SPECIAL:%04x>'%index
        else:
            need(index<len(elf.sections),'symbol section bounds')
            section=elf.sections[index]['name']
            need(section_counts[section]==1,'ambiguous symbol section '+section)
            if section in (ORIGINAL_SECTION,LEAF_SECTION): section='.target_ab72'
        rows.append((s['name'],section,s['value'],s['size'],s['info'],s['other']))
    return Counter(rows)

def relocation_rows(elf):
    rows=[]
    for r in elf.relocations:
        sym=r['symbol']; index=sym['index']
        section=elf.sections[index]['name'] if 0<index<len(elf.sections) else ('UND' if index==0 else 'ABS')
        if section in (ORIGINAL_SECTION,LEAF_SECTION): section='.target_ab72'
        target=r['owner'] in (ORIGINAL_SECTION,LEAF_SECTION)
        if target: continue  # target relocations are reported separately
        rows.append((r['owner'],r['offset'],r['type'],r['addend'],sym['name'],
                     section,sym['value'],sym['size'],sym['info'],sym['other']))
    return Counter(rows)

def experiment(placed_observer=None):
    pins={p:p.read_bytes() for p in owner.PINS}
    for p,h in owner.PINS.items(): need(owner.sha(pins[p])==h,'pin '+str(p))
    for name,h in v.PINS.items(): need(owner.sha((v.TOOL/name).read_bytes())==h,'tool pin '+name)
    compact=COMPACT.read_bytes(); need(owner.sha(compact)==COMPACT_SHA,'compact pin')
    need(owner.sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'BIN pin')
    need(pins[owner.OWNER].count(owner.BLOCK)==1,'owner anchor')
    manifest=json.loads(pins[owner.MANIFEST]); layout=json.loads(compact)
    units=manifest['native_units']+manifest['native_data_units']+[manifest['window'],manifest['opaque']]
    matches=[i for i,u in enumerate(units) if u['curated_unit']=='src/native/receive/state_leaf_reads.c']
    need(len(units)==140 and len(matches)==1,'owner input inventory')
    index=matches[0]; aliases=layout['candidate_aliases']
    need(len(aliases)==72 and aliases.get(ALIAS)==NAME,'alias map')
    elf_class=runpy.run_path(str(owner.PARSER))['ELF']; cases={}
    with tempfile.TemporaryDirectory(prefix='tsl9-ab72-aggregate-') as td:
        root=Path(td)
        for mode in ('c','cpp'):
            d=root/mode; d.mkdir()
            inputs=[]
            for u in units:
                folder=owner.BASELINE/mode/u['name']; localized=folder/'localized.o'
                path=localized if localized.is_file() else folder/'unit.o'
                need(path.is_file(),'missing input '+str(path)); inputs.append(path)
            split=d/'split.c'; leaf=d/'leaf.c'; splitobj=d/'split.o'; leafobj=d/'leaf.o'
            split.write_bytes(pins[owner.OWNER].replace(owner.BLOCK,b'',1))
            src=pins[owner.LEAF]; need(src.count(b'tsl9_ab72(void)')==1,'leaf rename anchor')
            leaf.write_bytes(src.replace(b'tsl9_ab72(void)',NAME.encode()+b'(void)'))
            flags=manifest['code_profiles']['queue-consumer-a0-a5'][mode]
            run([v.TOOL/'clang.exe',*flags,'-c',split,'-o',splitobj])
            run([v.TOOL/'clang.exe',*flags,'-fpic','-nostdinc','-c',leaf,'-o',leafobj])
            rebuilt=d/'rebuilt.o'; inserted=d/'inserted.o'
            run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*inputs,'-o',rebuilt])
            saved=owner.BASELINE/('NOT-FLASHABLE-unplaced-'+mode+'.o')
            need(saved.is_file() and saved.read_bytes()==rebuilt.read_bytes(),'baseline rebuild differs')
            new=inputs[:index]+[splitobj,leafobj]+inputs[index+1:]
            need(len(new)==141,'candidate input count')
            run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*new,'-o',inserted])
            a,b=elf_class(rebuilt),elf_class(inserted)
            need(check_target(a,ORIGINAL_SECTION)==v.EXPECTED,'original target bytes')
            # The candidate's unplaced bytes contain relocations; compare only other allocated sections here.
            need(LEAF_SECTION not in a.byname and ORIGINAL_SECTION not in b.byname,'target section inventory')
            check_target(b,LEAF_SECTION)
            pa,pb=alloc(a),alloc(b); pa.pop('.target_ab72'); pb.pop('.target_ab72')
            need(pa==pb,'non-target allocated sections changed')
            rows_a,rows_b=relocation_rows(a),relocation_rows(b)
            need(rows_a==rows_b,'non-target relocation projection changed')
            globals_a,globals_b=defined_globals(a),defined_globals(b)
            need(globals_a==globals_b,'global/weak defined symbol projection changed')
            undef_a,undef_b=Counter(aggregate.undefined(a)),Counter(aggregate.undefined(b))
            need(undef_b-undef_a==Counter({'tsl9_ab72_data':1}) and not undef_a-undef_b,
                 'unexpected undefined symbol delta')
            args=['--defsym='+key+'='+value for key,value in aliases.items()]
            aa=d/'baseline-alias.o'; bb=d/'candidate-alias.o'
            for src,dst in ((rebuilt,aa),(inserted,bb)):
                run([v.TOOL/'ld.lld.exe','-r','--no-relax',*args,src,'-o',dst])
            saved_alias=owner.BASELINE/('NOT-FLASHABLE-candidate-aliases-'+mode+'.o')
            need(saved_alias.is_file() and saved_alias.read_bytes()==aa.read_bytes(),'baseline alias differs')
            ea,eb=elf_class(aa),elf_class(bb)
            aggregate.verify_aliases(ea,aliases); aggregate.verify_aliases(eb,aliases)
            check_alias(ea); check_alias(eb)
            alias_globals_a,alias_globals_b=defined_globals(ea),defined_globals(eb)
            need(alias_globals_a==alias_globals_b,'alias global/weak defined symbol projection changed')
            bad_aliases=dict(aliases); bad_aliases[ALIAS]='tsl9_state_leaf_entry_ab68'
            wrong=d/'wrong-alias.o'
            wrong_args=['--defsym='+key+'='+value for key,value in bad_aliases.items()]
            run([v.TOOL/'ld.lld.exe','-r','--no-relax',*wrong_args,inserted,'-o',wrong])
            try: check_alias(elf_class(wrong))
            except ValueError: pass
            else: raise ValueError('wrong alias not detected')
            missing=d/'missing.o'
            without=new[:index+1]+new[index+2:]
            run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*without,'-o',missing])
            need(not definitions(elf_class(missing),NAME),'missing leaf undetected')
            duplicate=d/'duplicate.o'
            dup=run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*new,leafobj,'-o',duplicate],False)
            need('duplicate symbol: '+NAME in dup.stderr,'unexpected duplicate failure')
            target_reloc=[(r['owner'],r['offset'],r['type'],r['addend'],r['symbol']['name'])
                          for r in b.relocations if r['owner']==LEAF_SECTION]
            need(target_reloc==[(LEAF_SECTION,0,23,0,'tsl9_ab72_data'),
                                (LEAF_SECTION,4,24,0,'.Lpcrel_hi0')], 'target relocation profile')
            lo=[r for r in b.relocations if r['owner']==LEAF_SECTION and r['offset']==4][0]['symbol']
            need(lo['index']==b.byname[LEAF_SECTION]['index'] and lo['value']==0,'LO12 anchor')
            cases[mode]={'baseline_rebuilt_exact':True,'inputs_original':140,'inputs_candidate':141,
                         'other_allocated_sections_equal':True,'other_allocated_section_count':len(pa),
                         'other_relocation_rows_equal':rows_a==rows_b,
                         'defined_global_weak_projection_equal':True,
                         'defined_global_weak_count':sum(globals_a.values()),
                         'alias_defined_global_weak_projection_equal':True,
                         'alias_defined_global_weak_count':sum(alias_globals_a.values()),
                         'baseline_only_relocations':list((rows_a-rows_b).items())[:8],
                         'candidate_only_relocations':list((rows_b-rows_a).items())[:8],
                         'candidate_target_relocations':target_reloc,
                         'target_unplaced_bytes':check_target(b,LEAF_SECTION).hex(),
                         'baseline_alias_rebuilt_exact':True,'all_aliases_verified':len(aliases),
                         'new_undefined_symbol':'tsl9_ab72_data',
                         'missing_definition_detected':True,'duplicate_leaf_rejected':True,
                         'wrong_alias_rejected':True}
            if placed_observer is not None:
                cases[mode]['placed_observation']=placed_observer(mode,aa,bb,d,elf_class,v.TOOL/'ld.lld.exe',layout)
        need(all(p.read_bytes()==raw for p,raw in pins.items()) and COMPACT.read_bytes()==compact and
             owner.sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'input changed')
        for name,h in v.PINS.items(): need(owner.sha((v.TOOL/name).read_bytes())==h,'tool changed')
    return {'passed':False,'isolated_checks_passed':True,'cases':cases,
            'limitations':['unplaced ET_REL; target contains unresolved relocations',
                           'symbol projection excludes locals and cannot distinguish duplicate metadata',
                           'other relocation projection does not normalize all symbol ordinals',
                           'saved input provenance and tool dependency closure are trusted',
                           'not full graph placement, runtime ABI, hardware, or flashable firmware']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
