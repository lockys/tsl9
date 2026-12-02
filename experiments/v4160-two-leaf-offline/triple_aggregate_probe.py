#!/usr/bin/env python3
"""105C4+AB72+B3DA splits inserted into saved unplaced aggregate, diagnostic only."""
import hashlib
import json
import runpy
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
import dual_owner_probe as d

ROOT=d.ROOT
sys.path.insert(0,str(ROOT/'experiments/v4160-105c4-real-object-contract-next'))
import aggregate_insert_probe as common
import selected_link_probe as caller_pairs

HELPER=ROOT/'experiments/v4160-two-leaf-offline/dual_owner_probe.py'
HELPER_SHA='c001a8d7dd3b557f0cd5475576fea8f87b566d3f617d5270a9dc8da651071cf4'
COMPACT=ROOT/'src/compact-layout.json'
COMPACT_SHA='af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b'
ALIASES=('tsl9_events_external_ab72','tsl9_events_external_b3da')
DATA=('tsl9_ab72_data','tsl9_b3da_data')
UNPLACED_BYTES=(bytes.fromhex('17050000034505008280'),bytes.fromhex('17050000035505008280'))
THIRD=common.NAME
THIRD_ORIGINAL='.text.'+THIRD
THIRD_LEAF='.leaf'
THIRD_BYTES=bytes.fromhex('034535007115133515008280')
ALL_ORIGINAL=d.ORIGINAL_SECTIONS+(THIRD_ORIGINAL,)
ALL_LEAF=d.LEAF_SECTIONS+(THIRD_LEAF,)


def need(value,message):
    if not value: raise ValueError(message)


def norm(name):
    for i,(old,new) in enumerate(zip(ALL_ORIGINAL,ALL_LEAF)):
        if name in (old,new): return '.dual-target-%d'%i
    return name


def alloc(elf):
    rows={}
    for s in elf.sections:
        if not s['flags']&2 or s['name'] in ALL_ORIGINAL+ALL_LEAF: continue
        name=s['name']; need(name not in rows,'duplicate alloc '+name)
        rows[name]=(s['type'],s['flags'],s['size'],s['alignment'],None if s['type']==8 else elf.data(s))
    return rows


def globals_projection(elf):
    counts=Counter(s['name'] for s in elf.sections)
    need(len(elf.symbol_tables)==1,'single symbol table')
    rows=[]
    for s in elf.symbols:
        if s['info']>>4 not in (1,2) or s['index']==0: continue
        index=s['index']
        if index>=0xff00:
            need(index in (0xfff1,0xfff2),'reserved symbol index')
            section='<SPECIAL:%04x>'%index
        else:
            need(index<len(elf.sections),'symbol index bounds')
            section=elf.sections[index]['name']; need(counts[section]==1,'ambiguous section '+section)
            section=norm(section)
        rows.append((s['name'],section,s['value'],s['size'],s['info'],s['other']))
    return Counter(rows)


def reloc_projection(elf):
    rows=[]
    for r in elf.relocations:
        if r['owner'] in ALL_ORIGINAL+ALL_LEAF: continue
        s=r['symbol']; index=s['index']
        if index==0: section='UND'
        elif index>=0xff00:
            need(index in (0xfff1,0xfff2),'unsupported relocation symbol index')
            section='<SPECIAL:%04x>'%index
        else:
            need(index<len(elf.sections),'relocation symbol index bounds')
            section=elf.sections[index]['name']
        rows.append((r['owner'],r['offset'],r['type'],r['addend'],s['name'],norm(section),
                     s['value'],s['size'],s['info'],s['other']))
    return Counter(rows)


def check_leaf_relocations(elf):
    for section,external,expected in zip(d.LEAF_SECTIONS,DATA,UNPLACED_BYTES):
        need(section in elf.byname,'missing target '+section)
        need(elf.data(elf.byname[section])==expected,'leaf bytes '+section)
        entries=[r for r in elf.relocations if r['owner']==section]
        values=[(r['offset'],r['type'],r['addend'],r['symbol']['name']) for r in entries]
        need(values==[(0,23,0,external),(4,24,0,'.Lpcrel_hi0')],'leaf relocation '+section)
        lo=entries[1]['symbol']
        need(lo['index']==elf.byname[section]['index'] and lo['value']==0,'leaf LO anchor '+section)


def check_third(elf,section):
    symbols=d.definitions(elf,THIRD)
    need(len(symbols)==1 and section in elf.byname,'third definition')
    sym=symbols[0]
    need(sym['index']==elf.byname[section]['index'] and sym['value']==0 and
         sym['size']==12 and sym['info']==0x12 and sym['other']==0,'third symbol shape')
    need(elf.data(elf.byname[section])==THIRD_BYTES,'third target bytes')
    need(not [r for r in elf.relocations if r['owner']==section],'third target relocations')


def experiment(observer=None):
    sha=lambda b:hashlib.sha256(b).hexdigest()
    third_helper=common.survey.load_helper(); third_data=third_helper.snapshot()
    need(third_data['owner'].count(third_helper.BLOCK)==1,'third owner anchor')
    helper=HELPER.read_bytes(); need(sha(helper)==HELPER_SHA,'dual helper pin')
    pins=dict(d.owner.PINS); pins[d.AB_LEAF]=d.AB_SHA; pins[COMPACT]=COMPACT_SHA
    snapshot={p:p.read_bytes() for p in pins}
    for path,digest in pins.items(): need(sha(snapshot[path])==digest,'input pin '+str(path))
    for name,digest in d.v.PINS.items(): need(sha((d.v.TOOL/name).read_bytes())==digest,'tool pin '+name)
    image=d.v.IMAGE.read_bytes(); need(sha(image)==d.v.verify.IMAGE_SHA256,'image pin')
    for pc,expected in zip((0xab72,0xb3da,0x105c4),d.TARGET_BYTES+(THIRD_BYTES,)):
        need(image[pc-0x8000:pc-0x8000+len(expected)]==expected,'BIN target')
    manifest=json.loads(snapshot[d.owner.MANIFEST]); layout=json.loads(snapshot[COMPACT])
    units=manifest['native_units']+manifest['native_data_units']+[manifest['window'],manifest['opaque']]
    matches=[i for i,u in enumerate(units) if u['curated_unit']=='src/native/receive/state_leaf_reads.c']
    third_matches=[i for i,u in enumerate(units) if u['curated_unit']=='src/native/receive/feature_state_records.c']
    need(len(units)==140 and len(matches)==1 and len(third_matches)==1 and matches!=third_matches,'owner inventory')
    idx=matches[0]; third_idx=third_matches[0]
    aliases=layout['candidate_aliases']
    need(len(aliases)==72 and all(aliases.get(a)==n for a,n in zip(ALIASES,d.NAMES)),'alias map')
    original_source=snapshot[d.owner.OWNER]; split_source=d.split_source(original_source)
    candidates=[]
    for path,old,name in ((d.AB_LEAF,b'tsl9_ab72(void)',d.AB_NAME),
                          (d.owner.LEAF,b'tsl9_b3da(void)',d.B_NAME)):
        src=snapshot[path]; need(src.count(old)==1,'leaf anchor '+name)
        candidates.append(src.replace(old,name.encode()+b'(void)'))
    ELF=runpy.run_path(str(d.owner.PARSER))['ELF']; cases={}
    with tempfile.TemporaryDirectory(prefix='tsl9-triple-aggregate-') as tmp:
        root=Path(tmp)
        for mode in ('c','cpp'):
            work=root/mode; work.mkdir(); inputs=[]
            for unit in units:
                folder=d.owner.BASELINE/mode/unit['name']; local=folder/'localized.o'
                path=local if local.is_file() else folder/'unit.o'
                need(path.is_file(),'missing saved input '+str(path)); inputs.append(path)
            flags=manifest['code_profiles']['queue-consumer-a0-a5'][mode]; objects=[]
            for label,srcdata in (('split',split_source),('ab',candidates[0]),('b',candidates[1])):
                src=work/(label+'.c'); obj=work/(label+'.o'); src.write_bytes(srcdata)
                extra=['-fpic','-nostdinc'] if label!='split' else []
                d.command([d.v.TOOL/'clang.exe',*flags,*extra,'-c',src,'-o',obj]); objects.append(obj)
            extra_objects=[]
            for label,srcdata,extra in (('third-split',third_data['owner'].replace(third_helper.BLOCK,b'',1),[]),
                                        ('third-leaf',third_data['leaf'],['-Dleaf='+THIRD,'-nostdinc'])):
                src=work/(label+'.c'); obj=work/(label+'.o'); src.write_bytes(srcdata)
                d.command([d.v.TOOL/'clang.exe',*flags,*extra,'-c',src,'-o',obj]); extra_objects.append(obj)
            third_helper.check_target(third_helper.inspect(extra_objects[0].read_bytes()),'split',THIRD_BYTES)
            third_helper.check_target(third_helper.inspect(extra_objects[1].read_bytes()),'leaf',THIRD_BYTES)
            rebuilt=work/'rebuilt.o'; inserted=work/'inserted.o'
            ld=[d.v.TOOL/'ld.lld.exe','-m','elf32lriscv','-r','--no-relax']
            d.command([*ld,*inputs,'-o',rebuilt]); saved=d.owner.BASELINE/('NOT-FLASHABLE-unplaced-'+mode+'.o')
            need(saved.is_file() and saved.read_bytes()==rebuilt.read_bytes(),'saved baseline differs')
            new=[]
            for i,path in enumerate(inputs):
                new.extend(objects if i==idx else extra_objects if i==third_idx else [path])
            need(len(new)==143,'input count')
            d.command([*ld,*new,'-o',inserted]); a,b=ELF(rebuilt),ELF(inserted)
            d.verify_symbols(a,ELF(objects[0]),b)
            for section,expected in zip(d.ORIGINAL_SECTIONS,d.TARGET_BYTES):
                need(a.data(a.byname[section])==expected and section not in b.byname,'original target '+section)
            need(all(section not in a.byname for section in ALL_LEAF),'baseline target inventory')
            need(THIRD_ORIGINAL not in b.byname,'third old section retained')
            check_third(a,THIRD_ORIGINAL); check_third(b,THIRD_LEAF)
            need(len(caller_pairs.verify_prelink_pairs(a,THIRD_ORIGINAL))==2 and
                 len(caller_pairs.verify_prelink_pairs(b,THIRD_LEAF))==2,'third caller pairs')
            pa,pb=alloc(a),alloc(b); need(pa==pb,'non-target alloc changed')
            ra,rb=reloc_projection(a),reloc_projection(b); need(ra==rb,'non-target reloc changed')
            ga,gb=globals_projection(a),globals_projection(b); need(ga==gb,'global projection changed')
            ua,ub=Counter(common.undefined(a)),Counter(common.undefined(b))
            need(ub-ua==Counter(DATA) and not ua-ub,'undefined delta')
            check_leaf_relocations(b)
            aliasargs=['--defsym='+name+'='+target for name,target in aliases.items()]
            aa,bb=work/'baseline-alias.o',work/'candidate-alias.o'
            for src,dest in ((rebuilt,aa),(inserted,bb)):
                d.command([d.v.TOOL/'ld.lld.exe','-r','--no-relax',*aliasargs,src,'-o',dest])
            saved_alias=d.owner.BASELINE/('NOT-FLASHABLE-candidate-aliases-'+mode+'.o')
            need(saved_alias.read_bytes()==aa.read_bytes(),'saved aliased baseline differs')
            ea,eb=ELF(aa),ELF(bb)
            common.verify_aliases(ea,aliases); common.verify_aliases(eb,aliases)
            need(globals_projection(ea)==globals_projection(eb),'aliased global projection changed')
            for obj,name,alias in zip(objects[1:],d.NAMES,ALIASES):
                without=[p for p in new if p!=obj]; missing=work/'missing.o'
                d.command([*ld,*without,'-o',missing]); need(not d.definitions(ELF(missing),name),'missing leaf')
                duplicate=d.command([*ld,*new,obj,'-o',work/'duplicate.o'],False)
                need('duplicate symbol: '+name in duplicate.stderr,'duplicate leaf control')
                wrong=dict(aliases); wrong[alias]='tsl9_state_leaf_entry_ab68'
                wrongobj=work/'wrong-alias.o'
                d.command([d.v.TOOL/'ld.lld.exe','-r','--no-relax',
                           *['--defsym='+k+'='+value for k,value in wrong.items()],inserted,'-o',wrongobj])
                try: common.verify_aliases(ELF(wrongobj),aliases)
                except ValueError: pass
                else: raise ValueError('wrong alias undetected '+alias)
            missing=work/'third-missing.o'; without=[p for p in new if p!=extra_objects[1]]
            d.command([*ld,*without,'-o',missing]); missing_elf=ELF(missing)
            need(not d.definitions(missing_elf,THIRD) and THIRD in common.undefined(missing_elf),'missing third leaf')
            missing_calls=[r for r in missing_elf.relocations if r['symbol']['name']==THIRD]
            expected_calls={(name,off) for name,off,_ in caller_pairs.CALLERS}
            need(len(missing_calls)==2 and {(r['owner'],r['offset']) for r in missing_calls}==expected_calls and
                 all(r['type']==23 and r['addend']==0 and r['symbol']['index']==0 for r in missing_calls),
                 'missing third caller bindings')
            duplicate=d.command([*ld,*new,extra_objects[1],'-o',work/'third-duplicate.o'],False)
            need('duplicate symbol: '+THIRD in duplicate.stderr,'duplicate third leaf control')
            negative=work/'third-negative.o'; bad_aggregate=work/'third-negative-aggregate.o'
            d.command([d.v.TOOL/'clang.exe',*flags,'-Dleaf='+THIRD,'-DNEGATIVE','-nostdinc',
                       '-c',work/'third-leaf.c','-o',negative])
            d.command([*ld,*[negative if p==extra_objects[1] else p for p in new],'-o',bad_aggregate])
            try: check_third(ELF(bad_aggregate),THIRD_LEAF)
            except ValueError as error: need('third target bytes' in str(error),'wrong predicate rejected for unrelated reason')
            else: raise ValueError('wrong third predicate undetected')
            bad_alias=work/'third-negative-alias.o'
            d.command([d.v.TOOL/'ld.lld.exe','-r','--no-relax',*aliasargs,bad_aggregate,'-o',bad_alias])
            common.verify_aliases(ELF(bad_alias),aliases)
            cases[mode]={'baseline_rebuilt_exact':True,'baseline_alias_rebuilt_exact':True,
                         'inputs_original':140,'inputs_candidate':143,'non_target_alloc_sections':len(pa),
                         'non_target_relocation_rows':sum(ra.values()),'global_weak_rows':sum(ga.values()),
                         'projections_equal':True,'candidate_aliases_verified':len(aliases),
                         'candidate_undefined_delta':list(DATA),'target_relocations_checked':True,
                         'missing_duplicate_wrong_alias_controls':True,
                         'third_target_original_and_candidate_checked':True,'third_missing_duplicate_controls':True,
                         'third_caller_pairs_checked':2,
                         'third_wrong_predicate_detected':True}
            if observer is not None:
                cases[mode]['observer_result']=observer(mode,aa,bb,work,ELF,d.v.TOOL/'ld.lld.exe',layout,bad_alias)
    need(HELPER.read_bytes()==helper and all(p.read_bytes()==raw for p,raw in snapshot.items()) and
         d.v.IMAGE.read_bytes()==image and third_helper.snapshot()==third_data,'inputs changed')
    for name,digest in d.v.PINS.items(): need(sha((d.v.TOOL/name).read_bytes())==digest,'tool changed '+name)
    return {'passed':False,'isolated_checks_passed':True,'cases':cases,
            'limitations':['unplaced ET_REL and unresolved leaf relocations; no full graph placement',
             'non-target projections omit locals and do not establish all metadata or ABI',
             'aggregate addrsig identities and metadata are not compared',
             'saved baseline inputs and compiler dependency provenance are not fully pinned',
             'RAM witness, provider, runtime, flashability and hardware not proved']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
