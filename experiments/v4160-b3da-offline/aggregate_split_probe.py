#!/usr/bin/env python3
"""Insert B3DA split into the saved unplaced aggregate; diagnostic only."""
import importlib.util
import json
import runpy
import tempfile
from collections import Counter
from pathlib import Path
import owner_split_diagnostic as owner
import verify_compiled as v

ROOT=v.ROOT
AB=ROOT/'experiments/v4160-ab72-offline/aggregate_split_probe.py'
AB_SHA='330615f17c22c7b7b18aaf432cab26476ef16de0db641e5f997003b449adf084'
COMPACT=ROOT/'src/compact-layout.json'
COMPACT_SHA='af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b'
NAME=owner.NAME
ALIAS='tsl9_events_external_b3da'
ORIGINAL='.text.'+NAME
LEAF=v.SECTION


def need(ok,message):
    if not ok: raise ValueError(message)


def experiment(placed_observer=None):
    # Reuse only the sibling's projection and command helpers, not its AB72 experiment.
    raw=AB.read_bytes(); need(owner.sha(raw)==AB_SHA,'projection helper pin')
    spec=importlib.util.spec_from_file_location('b3da_aggregate_helpers',AB)
    h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
    h.NAME=NAME; h.ORIGINAL_SECTION=ORIGINAL; h.LEAF_SECTION=LEAF; h.ALIAS=ALIAS
    pins={p:p.read_bytes() for p in owner.PINS}
    for p,digest in owner.PINS.items(): need(owner.sha(pins[p])==digest,'input pin '+str(p))
    for name,digest in v.PINS.items(): need(owner.sha((v.TOOL/name).read_bytes())==digest,'tool pin '+name)
    compact=COMPACT.read_bytes(); need(owner.sha(compact)==COMPACT_SHA,'compact pin')
    need(owner.sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'image pin')
    need(pins[owner.OWNER].count(owner.BLOCK)==1,'owner anchor')
    manifest=json.loads(pins[owner.MANIFEST]); layout=json.loads(compact)
    units=manifest['native_units']+manifest['native_data_units']+[manifest['window'],manifest['opaque']]
    matches=[i for i,u in enumerate(units) if u['curated_unit']=='src/native/receive/state_leaf_reads.c']
    need(len(units)==140 and len(matches)==1,'owner inventory')
    idx=matches[0]; aliases=layout['candidate_aliases']
    need(len(aliases)==72 and aliases.get(ALIAS)==NAME,'alias map')
    ELF=runpy.run_path(str(owner.PARSER))['ELF']; cases={}
    with tempfile.TemporaryDirectory(prefix='tsl9-b3da-aggregate-') as tmp:
        root=Path(tmp)
        for mode in ('c','cpp'):
            d=root/mode; d.mkdir(); inputs=[]
            for u in units:
                folder=owner.BASELINE/mode/u['name']; localized=folder/'localized.o'
                path=localized if localized.is_file() else folder/'unit.o'
                need(path.is_file(),'missing input '+str(path)); inputs.append(path)
            split,leaf,splitobj,leafobj=d/'split.c',d/'leaf.c',d/'split.o',d/'leaf.o'
            split.write_bytes(pins[owner.OWNER].replace(owner.BLOCK,b'',1))
            src=pins[owner.LEAF]; need(src.count(b'tsl9_b3da(void)')==1,'leaf rename anchor')
            leaf.write_bytes(src.replace(b'tsl9_b3da(void)',NAME.encode()+b'(void)'))
            flags=manifest['code_profiles']['queue-consumer-a0-a5'][mode]
            h.run([v.TOOL/'clang.exe',*flags,'-c',split,'-o',splitobj])
            h.run([v.TOOL/'clang.exe',*flags,'-fpic','-nostdinc','-c',leaf,'-o',leafobj])
            rebuilt,inserted=d/'rebuilt.o',d/'inserted.o'
            h.run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*inputs,'-o',rebuilt])
            saved=owner.BASELINE/('NOT-FLASHABLE-unplaced-'+mode+'.o')
            need(saved.is_file() and saved.read_bytes()==rebuilt.read_bytes(),'baseline rebuild differs')
            new=inputs[:idx]+[splitobj,leafobj]+inputs[idx+1:]
            need(len(new)==141,'candidate input count')
            h.run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*new,'-o',inserted])
            a,b=ELF(rebuilt),ELF(inserted)
            need(h.check_target(a,ORIGINAL)==v.EXPECTED,'original target')
            need(LEAF not in a.byname and ORIGINAL not in b.byname,'target section inventory')
            h.check_target(b,LEAF)
            pa,pb=h.alloc(a),h.alloc(b); pa.pop('.target_ab72'); pb.pop('.target_ab72')
            need(pa==pb,'non-target alloc projection')
            ra,rb=h.relocation_rows(a),h.relocation_rows(b)
            need(ra==rb,'non-target relocation projection')
            ga,gb=h.defined_globals(a),h.defined_globals(b)
            need(ga==gb,'global definition projection')
            ua,ub=Counter(h.aggregate.undefined(a)),Counter(h.aggregate.undefined(b))
            need(ub-ua==Counter({'tsl9_b3da_data':1}) and not ua-ub,'undefined delta')
            target_rel=[(r['offset'],r['type'],r['addend'],r['symbol']['name'])
                        for r in b.relocations if r['owner']==LEAF]
            need(target_rel==[(0,23,0,'tsl9_b3da_data'),(4,24,0,'.Lpcrel_hi0')],'target relocation profile')
            lo=[r for r in b.relocations if r['owner']==LEAF and r['offset']==4][0]['symbol']
            need(lo['index']==b.byname[LEAF]['index'] and lo['value']==0,'LO12 anchor')
            args=['--defsym='+k+'='+value for k,value in aliases.items()]
            aa,bb=d/'baseline-alias.o',d/'candidate-alias.o'
            for source,out in ((rebuilt,aa),(inserted,bb)):
                h.run([v.TOOL/'ld.lld.exe','-r','--no-relax',*args,source,'-o',out])
            saved_alias=owner.BASELINE/('NOT-FLASHABLE-candidate-aliases-'+mode+'.o')
            need(saved_alias.is_file() and saved_alias.read_bytes()==aa.read_bytes(),'baseline alias differs')
            ea,eb=ELF(aa),ELF(bb)
            h.aggregate.verify_aliases(ea,aliases); h.aggregate.verify_aliases(eb,aliases)
            h.check_alias(ea); h.check_alias(eb)
            need(h.defined_globals(ea)==h.defined_globals(eb),'alias global projection')
            wrong=dict(aliases); wrong[ALIAS]='tsl9_state_leaf_entry_ab68'
            bad=d/'wrong.o'; h.run([v.TOOL/'ld.lld.exe','-r','--no-relax',
                                     *['--defsym='+k+'='+value for k,value in wrong.items()],inserted,'-o',bad])
            try: h.check_alias(ELF(bad))
            except ValueError: pass
            else: raise ValueError('wrong alias not detected')
            missing=d/'missing.o'; without=new[:idx+1]+new[idx+2:]
            h.run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*without,'-o',missing])
            need(not h.definitions(ELF(missing),NAME),'missing leaf not detected')
            dup=h.run([v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax',*new,leafobj,'-o',d/'duplicate.o'],False)
            need('duplicate symbol: '+NAME in dup.stderr,'duplicate candidate diagnostic')
            cases[mode]={'baseline_rebuilt_exact':True,'inputs_original':140,'inputs_candidate':141,
                         'other_allocated_sections_equal':True,'other_allocated_section_count':len(pa),
                         'other_relocation_rows_equal':True,'global_weak_projection_equal':True,
                         'global_weak_count':sum(ga.values()),'baseline_alias_rebuilt_exact':True,
                         'aliases_verified':len(aliases),'target_unplaced_bytes':h.check_target(b,LEAF).hex(),
                         'candidate_target_relocations':target_rel,'new_undefined_symbol':'tsl9_b3da_data',
                         'missing_definition_detected':True,'duplicate_leaf_rejected':True,'wrong_alias_rejected':True}
            if placed_observer is not None:
                cases[mode]['placed_observation']=placed_observer(mode,aa,bb,d,ELF,v.TOOL/'ld.lld.exe',layout)
    need(AB.read_bytes()==raw and COMPACT.read_bytes()==compact and
         all(p.read_bytes()==data for p,data in pins.items()) and
         owner.sha(v.IMAGE.read_bytes())==v.verify.IMAGE_SHA256,'input changed')
    for name,digest in v.PINS.items(): need(owner.sha((v.TOOL/name).read_bytes())==digest,'tool changed '+name)
    return {'passed':False,'isolated_checks_passed':True,'cases':cases,
            'limitations':['unplaced ET_REL, target has unresolved relocations',
                           'projections omit locals and cannot distinguish duplicate metadata',
                           'saved inputs and compiler dependency provenance incomplete',
                           'not full graph, runtime ABI, device or flashable firmware']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError) as e: print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
