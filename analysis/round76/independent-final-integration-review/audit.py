"""Read-only R76 ELF review; writes only this evidence package.

No compiler/linker/target is launched. Original carriers are never opened.
Admitted data bytes are read ONLY from retained compiled ELF sections and are
reported as bounds/hashes, never as literals, strings or decoded contents.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
R=HERE.parent
W=R.parent
P=R/'model-root/experiments/tsl9-contract-model'
OLD=W/'seventy-fifth-round'
SHARED=W/'seventieth-round/independent-memory-implementation-review'
CONTRACT=R/'independent-data-extent-contract'
RAW_SHA='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
GUARDS={}
SKIPPED=[]
KNOWN_CARRIERS={RAW_SHA}

def sha(b):return hashlib.sha256(b).hexdigest()

def guard(p):
 p=Path(p).resolve()
 assert p.suffix.lower()!='.bin','original carriers must not be opened'
 b=p.read_bytes();GUARDS[str(p)]={'path':str(p),'bytes':len(b),'sha256':sha(b)}
 return b

def read(p):return json.loads(guard(p).decode('utf-8-sig'))

def verify_member(folder,name):
 seal=read(folder/'final-audit.json')
 member=next(x for x in seal['members']if x['path']==name)
 b=guard(folder/name)
 assert len(b)==member['bytes']and sha(b)==member['sha256']
 return b

def reader():
 verify_member(SHARED,'audit.py')
 spec=importlib.util.spec_from_file_location('R70_independent_ELF_reader',SHARED/'audit.py')
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 return mod

def source_guards(j):
 for path,digest in j.get('source_sha256',{}).items():
  p=Path(path)
  if p.suffix.lower()=='.bin':
   assert digest in KNOWN_CARRIERS
   SKIPPED.append({'path':str(p),'claimed_carrier_sha256':digest,'independently_opened':False})
  else:
   assert sha(guard(p))==digest,str(p)

def intermediate_sources(j):
 rows=[]
 for path,digest in j['source_sha256'].items():
  p=Path(path)
  if p.suffix.lower()=='.bin':
   assert digest==RAW_SHA
   rows.append({'original_path':str(p),'claimed_sha256':digest,'opened':False});continue
  if p.name=='verify-target-dependency-closure-native.ps1':
   actual=R/'prior-code-phase'/p.name;b=guard(actual)
   assert len(b)==203642 and sha(b)==digest=='4e478bf6b4644fb6e710574d41b9d4ac8d69d1601c03ec01852d7a44f3dc7e1d'
   rows.append({'original_path':str(p),'exact_retained_preimage':str(actual),'bytes':len(b),'sha256':sha(b)})
  elif p.name=='target_dependency_closure.c':
   current=guard(p);b=current[:1063997]
   assert len(b)==1063997 and sha(b)==digest=='af70f9c793de00828e7e4e3ace3794e0fbc9393faf142c4115f6e7a45a7b110c'
   rows.append({'original_path':str(p),'exact_retained_preimage':'current source complete prefix','bytes':len(b),'sha256':sha(b)})
  else:
   b=guard(p);assert sha(b)==digest
   rows.append({'original_path':str(p),'unchanged_current_preimage':True,'bytes':len(b),'sha256':sha(b)})
 return rows

def elf_from(mod,path,verify_current_sources=True):
 j=read(path);assert j['passed']is True
 for name in ['network','hardware','original_executed','reconstructed_target_executed','emulation','native_bin','linked_image']:
  assert j.get(name,False)is False,(path,name)
 if verify_current_sources:source_guards(j)
 e=mod.ELF(j['object'])
 assert e.path.stat().st_size==j['object_bytes']
 assert len(e.relocs)==j['relocations']
 # Whole hashes are independently checked only if no excluded initializer is
 # present. Memory-level objects retain that separate opaque boundary.
 has_opaque=any(s['name']in mod.SKIP for s in e.sections)
 if not has_opaque:
  assert sha(guard(e.path))==j['object_sha256']
 return j,e,has_opaque

def fn_bytes(e,s):
 sec=e.sections[s['index']]
 assert sec['flags']&4 and sec['type']==1
 b=e.payload(sec)
 assert s['value']+s['size']<=len(b)
 return b[s['value']:s['value']+s['size']]

def physical(e):
 return len({(s['index'],s['value'],s['size'])for s in e.functions().values()})

def snapshot(e):
 f=e.functions()
 return {'physical_functions':physical(e),'FUNC_names':len(f),
         'public_FUNC':sum(s['binding']==1 and s['visibility']==0 for s in f.values()),
         'hidden_FUNC':sum(s['binding']==1 and s['visibility']==2 for s in f.values()),
         'public_OBJECT':sum(s['index']and s['type']==1 and s['binding']==1 and s['visibility']==0 for s in e.symbols),
         'UND':len(e.und()),'relocations':len(e.relocs),
         'readonly_bytes':sum(s['size']for s in e.sections if s['type']==1 and s['flags']&2 and not s['flags']&5),
         'NOBITS_bytes':sum(s['size']for s in e.sections if s['type']==8 and s['flags']&2),
         'opaque_initializer_read':False}

def canonical_reloc(e,r):
 s=r['symbol'];sec=e.sections[r['section']]
 if s['binding']in(1,2) and s['name']:
  target=('named',s['name'],r['addend'])
 elif s['index']==0:
  target=('undefined',s['name'],r['addend'])
 elif s['index']==0xfff1:
  target=('absolute',s['value']+r['addend'])
 else:
  target=('local',e.sections[s['index']]['name'],s['value']+r['addend'])
 return (sec['name'],r['offset'],r['type'],target)

def preserve(old,new,expected_new_relocations=None):
 of,nf=old.functions(),new.functions()
 assert set(of)<=set(nf)
 for name,s in of.items():
  t=nf[name]
  assert(s['size'],s['type'],s['binding'],s['visibility'])==(t['size'],t['type'],t['binding'],t['visibility']),name
  assert fn_bytes(old,s)==fn_bytes(new,t),name
 orr=Counter(canonical_reloc(old,r)for r in old.relocs)
 nrr=Counter(canonical_reloc(new,r)for r in new.relocs)
 assert not(orr-nrr),'old relocation site/target/type was lost'
 if expected_new_relocations is not None:
  assert len(new.relocs)-len(old.relocs)==expected_new_relocations
 old_ro=[]
 for s in old.sections:
  if s['type']!=1 or not(s['flags']&2)or s['flags']&5 or s['name']in('.tsl9_runtime_initializer','.rodata.tsl9_init_image'):continue
  t=new.section(s['name'])
  assert(s['type'],s['flags'],s['size'])==(t['type'],t['flags'],t['size'])
  ob,nb=old.payload(s),new.payload(t)
  assert ob==nb,s['name']
  old_ro.append({'section':s['name'],'bytes':len(ob),'sha256':sha(ob)})
 return {'old_FUNC_names_preserved':len(of),'old_physical_functions_preserved':physical(old),
         'old_relocations_preserved':len(old.relocs),'old_readonly':old_ro,
         'old_readonly_bytes':sum(x['bytes']for x in old_ro)}

def proposal():
 verify_member(CONTRACT,'contract.json')
 c=read(CONTRACT/'contract.json');cap=read(R/'data-window-capture.json');scope=read(R/'data-window-scope.json')
 assert cap['passed']and scope['passed']
 assert cap['proposal_sha256']==sha(guard(R/'data-window-scope.json'))
 assert cap['only_declared_data_slices_selected']is True
 assert cap['other_opaque_identity_ROM_payload_selected']is False
 assert cap['privacy_scan_passed']is True and cap['raw_values_printed']is False
 assert cap['physical_ROM_ABI_verified']is False
 assert cap['provider_count']==30 and cap['disjoint_groups']==27 and cap['selected_bytes']==546
 assert cap['observed_or_requested_bytes']==545 and cap['extra_numeric_address_carrier_prefix_bytes']==1
 expected=[]
 for r in c['records']:
  if 'selected_window_proposal'not in r:continue
  s=r['selected_window_proposal']
  expected.append({'name':r['name'],'original_point':r['original_point'],'start':s['start'],
   'end_exclusive':s['end_exclusive'],'bytes':s['bytes'],'category':r['category'],
   'condition':r['condition'],'observed_or_requested_window':r['observed_or_requested_window'],
   'evidence_PCs':r['evidence_PCs'],'original_object_extent_proved':False})
 expected.sort(key=lambda x:x['start'])
 captured=[{k:v for k,v in x.items()if k!='raw_sha256'}for x in cap['windows']]
 assert captured==scope['windows']
 assert sha(json.dumps(captured,sort_keys=True).encode())==scope['source_selected_records_sha256']
 condition_drift=[]
 for old,current in zip(captured,expected):
  assert {k:v for k,v in old.items()if k!='condition'}=={k:v for k,v in current.items()if k!='condition'}
  if old['condition']!=current['condition']:
   assert old['name']in['__tsl9_opaque_address_1a0c8','__tsl9_opaque_address_1a0ec','__tsl9_opaque_address_1a110']
   condition_drift.append({'name':old['name'],'capture_phase_condition':old['condition'],
                           'later_sealed_contract_condition':current['condition'],'bounds_and_PC_sets_unchanged':True})
 cap['_independent_condition_phase_differences']=condition_drift
 groups=[]
 for x in expected:
  if groups and x['start']<=groups[-1]['end_exclusive']:
   groups[-1]['end_exclusive']=max(groups[-1]['end_exclusive'],x['end_exclusive']);groups[-1]['members'].append(x['name'])
  else:groups.append({'start':x['start'],'end_exclusive':x['end_exclusive'],'members':[x['name']]})
 for g in groups:g.update(bytes=g['end_exclusive']-g['start'],name='tsl9_ro_window_%x'%g['start'],input_section='.rodata.tsl9_ro_window_%x'%g['start'])
 assert groups==scope['groups']==[{k:v for k,v in g.items()if k!='raw_sha256'}for g in cap['groups']]
 assert len(groups)==27 and sum(g['bytes']for g in groups)==546
 assert set(cap['remaining_data_names'])=={x['name']for x in c['records']if 'selected_window_proposal'not in x}
 producer=guard(Path('exports/re-tsl9-r76/prepare-data-windows.py')).decode('utf-8')
 assert RAW_SHA in producer and 'assert not sensitive'in producer
 assert 'privacy_scan_passed=True'in producer and 'raw_values_printed=False'in producer
 return c,cap

def provider_ok(s,sec,start,size):
 return(s['binding'],s['type'],s['visibility'],s['value'],s['size'])==(1,1,0,start,size)and(sec['type'],sec['flags'])==(1,2)

def data_check(e,cap):
 windows={x['name']:x for x in cap['windows']};rows=[]
 for g in cap['groups']:
  first=e.symbol(g['members'][0]);sec=e.sections[first['index']]
  assert sec['type']==1 and sec['flags']==2 and sec['size']==g['bytes'],g['name']
  assert sec['alignment']==4
  assert not any(r['section']==sec['index']for r in e.relocs),g['name']
  raw=e.payload(sec);assert sha(raw)==g['raw_sha256']
  members=[]
  for name in g['members']:
   x=windows[name];s=e.symbol(name);offset=x['start']-g['start']
   assert s['index']==sec['index']and provider_ok(s,sec,offset,x['bytes']),name
   assert sha(raw[offset:offset+x['bytes']])==x['raw_sha256'],name
   members.append({'name':name,'offset':offset,'size':s['size'],'binding':'GLOBAL','type':'OBJECT','visibility':'DEFAULT','slice_sha256_verified':True})
  rows.append({'original_start':g['start'],'original_end_exclusive':g['end_exclusive'],'section':sec['name'],
               'bytes':len(raw),'raw_sha256':sha(raw),'relocations_in_data':0,'members':members})
 assert len(rows)==27 and sum(x['bytes']for x in rows)==546
 assert sum(len(x['members'])for x in rows)==30
 return {'groups':rows,'bytes_verified':546,'providers_verified':30,'raw_values_reported':False,
         'captured_window_size_is_not_original_object_extent':True,'original_carrier_independently_read':False}

def source_prefix(oldj,newj):
 def named(j,name):return next(Path(p)for p in j['source_sha256']if Path(p).name==name)
 a=guard(named(oldj,'target_dependency_closure.c'));b=guard(named(newj,'target_dependency_closure.c'))
 assert b.startswith(a)
 return {'prior_C_bytes':len(a),'prior_C_sha256':sha(a),'exact_complete_prefix_preserved':True,
         'new_C_bytes':len(b),'new_C_sha256':sha(b),'appended_bytes':len(b)-len(a)}

def mutations():
 s={'binding':1,'type':1,'visibility':0,'value':16,'size':16};sec={'type':1,'flags':2}
 assert provider_ok(s,sec,16,16)
 cases=[]
 for key,bad in [('binding',2),('type',0),('visibility',2),('value',15),('size',15)]:
  t=copy.deepcopy(s);t[key]=bad;assert not provider_ok(t,sec,16,16)
  cases.append({'name':'reject_provider_'+key,'passed':True})
 t=dict(sec,flags=3);assert not provider_ok(s,t,16,16)
 cases.append({'name':'reject_writable_data','passed':True})
 return {'type':'bounded host metadata mutations only','checks':len(cases),'failures':0,'cases':cases,
         'firmware_executed_or_emulated':False}

def unit_review(mod,cap):
 out={}
 for lang in ['c','cpp']:
  oldj,old,_=elf_from(mod,OLD/f'unit-{lang}.json')
  codej,code,_=elf_from(mod,R/f'code-unit-{lang}.json',verify_current_sources=False)
  history_sources=intermediate_sources(codej)
  newj,new,_=elf_from(mod,R/f'unit-{lang}.json')
  assert len(newj['dependency_bodies'])==236 and newj['original_code_bytes']==26776 and newj['original_instructions']==8749
  assert all(x['nonrelocated_bytes_identical']for x in newj['dependency_bodies'])
  assert snapshot(new)=={'physical_functions':236,'FUNC_names':263,'public_FUNC':236,'hidden_FUNC':27,
    'public_OBJECT':30,'UND':103,'relocations':2369,'readonly_bytes':1582,'NOBITS_bytes':0,'opaque_initializer_read':False}
  preserved=preserve(old,new,258);assert preserved['old_readonly_bytes']==1036
  unchanged_code=preserve(code,new,0)
  assert set(code.functions())==set(new.functions())
  data=data_check(new,cap)
  body_by_name={x['name']:x for x in newj['dependency_bodies']}
  for x in newj['callback_entry_aliases']:
   a=new.symbol(x['name']);t=new.symbol(x['target']);body=body_by_name[x['target']]
   assert(a['index'],a['value'],a['size'])==(t['index'],t['value'],t['size'])
   assert(a['binding'],a['type'],a['visibility'])==(1,2,2)
   assert x['va']==body['original_va']and x['bytes']==body['expected_bytes']==t['size']
  consumed=code.und()-new.und();assert len(consumed)==12 and consumed<=set(x['name']for x in cap['windows'])
  assert not(new.und()-code.und())
  assert newj['object_bytes']==147372
  assert newj['object_sha256']=='4255775174e9b5bdbc10eb710a1f925da1d45a0099535251acd1ab87da5d3c4f'
  out[lang]={'object':newj['object'],'object_bytes':newj['object_bytes'],'independently_verified_whole_sha256':newj['object_sha256'],
    'counts':snapshot(new),'source_prefix':source_prefix(oldj,newj),'old_R75_preservation':preserved,
    'code_only_R76_preservation':unchanged_code,'code_only_to_data_UND_consumed':sorted(consumed),
    'intermediate_code_only_source_guards':{'role':'historical exact preimages independently bound',
      'preimages':history_sources,'current_reused_PS_not_mislabelled_as_old_preimage':True,
      'retained_intermediate_ELF_whole_hash_independently_verified':True},
    'data':data,'ELF_metadata_sha256':new.meta_sha}
 assert out['c']['independently_verified_whole_sha256']==out['cpp']['independently_verified_whole_sha256']
 return out

def active_components(oldj,newj):
 def key(p):return re.sub(r'-[0-9a-f]{32}$','',Path(p).stem)
 old={key(x['object']):x for x in oldj['components']}
 new={key(x['object']):x for x in newj['components']}
 assert len(old)==len(new)==37 and set(old)==set(new)
 changed=[]
 for name,x in new.items():
  b=guard(Path(x['object']));assert len(b)==x['object_bytes']and sha(b)==x['object_sha256']
  if old[name]['object_sha256']!=x['object_sha256']:changed.append(name)
 assert set(changed)=={'target_dependency_closure','target_feature_init'},changed
 # Source append proof is separate from compiled object preservation.
 oc={Path(p).name:Path(p)for p in oldj['source_sha256']if Path(p).suffix.lower()=='.c'}
 nc={Path(p).name:Path(p)for p in newj['source_sha256']if Path(p).suffix.lower()=='.c'}
 assert set(oc)==set(nc)
 prefixes=[]
 for name,a in oc.items():
  ab,bb=guard(a),guard(nc[name]);assert bb.startswith(ab),name
  if ab!=bb:prefixes.append({'source':name,'complete_prior_bytes':len(ab),'prior_sha256':sha(ab),'appended_bytes':len(bb)-len(ab)})
 assert{r['source']for r in prefixes}=={'target_dependency_closure.c','target_feature_init.c'}
 return{'components':37,'unchanged_raw_objects':35,'changed_containers':changed,'changed_C_full_prefixes':prefixes}

def data_layout(plan,cap):
 rows=[]
 for g in cap['groups']:
  matches=[p for p in plan['groups']if any(m.get('input_section')==g['input_section']for m in p['members'])]
  assert len(matches)==1
  p=matches[0];assert p['kind']=='readonly'and p['original_va']==g['start']and p['bytes']==g['bytes']
  assert p['captured_window']is True and p['original_object_extent_proved']is False and p['raw_sha256']==g['raw_sha256']
  m=next(x for x in p['members']if x['input_section']==g['input_section'])
  assert m['original_va']==g['start']and m['bytes']==g['bytes']and m['output_offset']==0
  rows.append({'input_section':g['input_section'],'output_section':p['output_section'],'planned_original_va':p['original_va'],'bytes':p['bytes']})
 assert len(rows)==27
 return rows

def full_review(mod,cap,units):
 plan=read(P/'layout/known-runtime-layout.json')
 memory_plan=read(P/'layout/runtime-memory.json')
 assert plan['original_VAs_are_a_link_plan']is True and plan['final_VMA_or_LMA_proved']is False
 assert plan['readonly_bytes']==3023 and plan['undefined']==51 and plan['relocations']==4591
 mapping=data_layout(plan,cap)
 outputs={}
 for lang in ['c','cpp']:
  opj,op,_=elf_from(mod,OLD/f'platform-{lang}.json')
  pj,p,_=elf_from(mod,R/f'platform-{lang}.json')
  assert snapshot(p)=={'physical_functions':618,'FUNC_names':707,'public_FUNC':403,'hidden_FUNC':89,
    'public_OBJECT':31,'UND':51,'relocations':4591,'readonly_bytes':3023,'NOBITS_bytes':0,'opaque_initializer_read':False}
  if lang=='c':
   assert pj['object_bytes']==314232
   assert pj['object_sha256']=='d7fb74f3b9208dbc746beb6d859af479c569fd669b461f5b79243fe5c56a97cb'
  preserved=preserve(op,p,258);assert preserved['old_readonly_bytes']==2477
  callbacks={x['name']for x in pj['callback_entry_aliases']};assert len(callbacks)==27
  consumed=op.und()-p.und();assert consumed==callbacks|{x['name']for x in cap['windows']}
  assert len(consumed)==57 and not(p.und()-op.und())
  assert len(pj['exports'])==434
  allaliases=pj['internal_aliases']+pj['callback_entry_aliases']
  assert len(allaliases)==89
  for x in allaliases:
   a=p.symbol(x['name']);t=p.symbol(x['target'])
   assert(a['index'],a['value'],a['size'])==(t['index'],t['value'],t['size'])
   assert(a['binding'],a['type'],a['visibility'])==(1,2,2)
  old_aliases={x['name']for x in opj['internal_aliases']}
  added=[x for x in pj['internal_aliases']if x['name']not in old_aliases]
  assert len(added)==1 and added[0]['name']=='tsl9_internal_r76_b060'and added[0]['target']=='tsl9_feature_init_b060'and added[0]['bytes']==18
  components=active_components(opj,pj)
  for x in pj['vector_slots']:assert x in opj['vector_slots']
  assert len(pj['vector_slots'])==82
  data=data_check(p,cap)
  olj,ol,_=elf_from(mod,OLD/f'layout-{lang}.json')
  lj,l,_=elf_from(mod,R/f'layout-{lang}.json')
  layout_pres=preserve(ol,l,258);assert layout_pres['old_readonly_bytes']==2477
  assert snapshot(l)==snapshot(p)
  assert len(lj['groups'])==len(olj['groups'])+64
  assert lj['synthetic_allocated_padding_bytes']==0 and lj['normalized_relocations_preserved']is True
  assert lj['all_function_bytes_and_metadata_preserved']is True and lj['final_VMA_or_LMA_proved']is False
  ld=data_check(l,cap)
  for x in mapping:
   s=l.section(x['output_section']);assert s['address']==0 and s['size']==x['bytes']
  omj,om,old_opaque=elf_from(mod,OLD/f'memory-{lang}.json')
  mj,m,opaque=elf_from(mod,R/f'memory-{lang}.json')
  assert old_opaque and opaque
  mem_pres=preserve(om,m,258)
  ms=snapshot(m)
  assert ms['physical_functions']==618 and ms['FUNC_names']==707 and ms['hidden_FUNC']==89
  assert ms['relocations']==4591 and ms['UND']==13 and ms['readonly_bytes']==3159 and ms['NOBITS_bytes']==35152
  assert mj['memory_aliases']==omj['memory_aliases']and len(mj['memory_aliases'])==38 and mj['aliases_bound']==38
  assert mj['unit_sha256']==omj['unit_sha256']and mj['unit_bytes']==omj['unit_bytes']==2540
  assert mj['initializer_sha256']==omj['initializer_sha256']and mj['initializer_bytes']==136
  assert mj['opaque_initializer_preserved']is True and mj['data_destination_bytes']==136 and mj['bss_zero_bytes']==35016
  assert mj['stack_top_bound']is False and mj['provider_callability_verified']is False and mj['ota_verified']is False
  assert m.und()==set(cap['remaining_data_names'])|{'__tsl9_rom_entry','__tsl9_stack_top'}
  alias_names={a['name']for a in mj['memory_aliases']}
  assert m.und()==p.und()-alias_names and alias_names<=p.und()
  assert mj['new_functions']==0 and mj['strict_final_link_rejected']is True and mj['strict_final_link_exit']!=0
  assert mj['strict_undefined_fatal']==13
  diag=guard(Path(mj['strict_diagnostic']));assert sha(diag)==mj['strict_diagnostic_sha256']
  fatal=set(re.findall(r'undefined symbol: ([A-Za-z_][A-Za-z0-9_]*)',diag.decode('utf-8','replace')))
  assert fatal==m.und()
  writable=[s for s in m.sections if s['flags']&3==3]
  assert len(writable)==1 and writable[0]['type']==8 and writable[0]['size']==35152
  md=data_check(m,cap)
  h=read(R/f'host-{lang}.json');assert h['passed']and h['exit_code']==0
  source_guards(h)
  assert h['native_source_guards_checked']==108 and len(h['source_sha256'])==117
  assert h['preserved_frozen_native_source_guards']==53 and h['unchanged_frozen_native_source_guards']==41 and h['appended_frozen_source_guards']==12
  assert h['complete_previous_container_prefixes_checked']==18
  assert h['result']['passed']and h['result']['checks']==2540 and h['result']['failures']==0
  assert h['result']['target_executed']is False and h['result']['emulation']is False and h['result']['hardware']is False
  outputs[lang]={'platform':{'object':pj['object'],'independently_verified_whole_sha256':pj['object_sha256'],'counts':snapshot(p),
      'old_R75_preservation':preserved,'consumed_old_UND_names':sorted(consumed),'no_new_UND':True,
      'all_strong_hidden_aliases_verified':89,'additional_old_body_alias':added,'components':components,'data':data},
    'layout':{'object':lj['object'],'independently_verified_whole_sha256':lj['object_sha256'],'counts':snapshot(l),
      'old_R75_preservation':layout_pres,'data':ld,'new_data_output_plan':mapping,'all_serialized_sh_addr_zero':True,
      'synthetic_allocated_padding_bytes':0,'final_VMA_or_LMA_proved':False},
    'memory':{'object':mj['object'],'parent_claimed_whole_sha256':mj['object_sha256'],'independently_read_whole_sha256':False,
      'ELF_metadata_sha256':m.meta_sha,'counts':ms,'old_R75_preservation_except_unread_initializer':mem_pres,
      'RAM_aliases_exactly_unchanged':38,'memory_unit_parent_SHA_unchanged':mj['unit_sha256'],
      'initializer_bytes':136,'initializer_content_independently_read':False,'initializer_parent_claim_unchanged':True,
      'data':md,'strict_final_actual_failed':True,'strict_fatal_names':sorted(fatal),'hardware_ready':False},
    'host':{'receipt_passed':True,'checks':2540,'failures':0,'native_guards':108,'host_input_guards':117,
      'frozen53_preserved':True,'whole41_prefix12':True,'history_prefixes':18,'validation_is_metadata_only':True}}
 correction=guard(R/'VALIDATION-CORRECTION.md').decode('utf-8')
 assert 'ELF magic byte70'in correction and 'before linking'in correction
 return {'languages':outputs,'parent_renderer_correction_retained':True,'correction_does_not_change_target_bodies_or_data':True,
         'input_section_plan_not_physical_layout_or_provider_proof':True}

def opaque_artifact_readback(ev):
 """Bind memory artifacts without reading the opaque initializer interval."""
 mod=reader();rows=[];cap=read(R/'data-window-capture.json')
 for lang in ['c','cpp']:
  old_receipt=read(OLD/f'memory-{lang}.json')
  current=ev['integration']['languages'][lang]['memory']
  for phase,path,claim in [('R75',old_receipt['object'],old_receipt['object_sha256']),
                           ('R76',current['object'],current['parent_claimed_whole_sha256'])]:
   e=mod.ELF(path);excluded=sorted((s['offset'],s['size'],s['name'])for s in e.sections if s['name']in mod.SKIP)
   assert len(excluded)==1 and sum(x[1]for x in excluded)==136
   if phase=='R76':
    assert e.meta_sha==current['ELF_metadata_sha256']
    data_check(e,cap)
   pos=0;segments=[];digest=hashlib.sha256();size=e.path.stat().st_size
   for off,count,name in excluded:
    assert pos<=off and off+count<=size
    segments.append((pos,off-pos));pos=off+count
   segments.append((pos,size-pos))
   with e.path.open('rb')as f:
    for off,count in segments:
     f.seek(off);b=f.read(count);assert len(b)==count
     digest.update(off.to_bytes(8,'little'));digest.update(count.to_bytes(8,'little'));digest.update(b)
   rows.append({'phase':phase,'language':lang,'path':str(e.path),'bytes':size,
     'parent_claimed_whole_sha256':claim,'whole_hash_independently_read':False,
     'metadata_sha256':e.meta_sha,'excluded_opaque_intervals':[{'offset':o,'bytes':n,'section':s}for o,n,s in excluded],
     'length_prefixed_readable_spans_sha256':digest.hexdigest(),'readable_bytes':sum(n for _,n in segments),
     'opaque_initializer_bytes_read':0})
 return rows

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--complete',action='store_true');ap.add_argument('--seal',action='store_true')
 args=ap.parse_args();assert not(HERE/'final-audit.json').exists(),'sealed package immutable'
 if args.seal:
  ev=read(HERE/'evidence.json');assert ev['complete']is True
  expected={'README.md','audit.py','evidence.json'}
  assert {p.name for p in HERE.iterdir()if p.is_file()}==expected
  for x in ev['input_guards']:
   p=Path(x['path']);assert p.stat().st_size==x['bytes']and sha(p.read_bytes())==x['sha256'],p
  producer=ev['completed_full_review_producer']
  assert sha(producer['exact_source_utf8'].encode('utf-8'))==producer['sha256']and producer['actual_exit_code']==0
  partial=opaque_artifact_readback(ev)
  members=[{'path':n,'bytes':(HERE/n).stat().st_size,'sha256':sha((HERE/n).read_bytes())}for n in sorted(expected)]
  out={'schema':'R76-independent-final-integration-seal','sealed':True,'members':members,'input_guards':ev['input_guards'],
       'phase':ev['phase'],'non_build_files':4,'full_review_actual_checker_sha256':producer['sha256'],
       'seal_finalizer_sha256':sha((HERE/'audit.py').read_bytes()),'opaque_artifact_readback':partial,
       'target_ready':False,'target_executed':False,'network':False,'hardware':False}
  (HERE/'final-audit.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
  b=(HERE/'final-audit.json').read_bytes();assert all(sha((HERE/x['path']).read_bytes())==x['sha256']for x in members)
  print(json.dumps({'sealed':True,'bytes':len(b),'sha256':sha(b),'files':4}));return
 mod=reader();contract,cap=proposal();units=unit_review(mod,cap)
 result={'schema':'R76-independent-native-data-integration-review','complete':False,
   'phase':'R76 staged unit review; delivered product still R75 when this checkpoint was collected',
   'unit':units,'host_metadata_mutations':mutations(),
   'historical_condition_text_differences':cap['_independent_condition_phase_differences'],
   'source_boundary':{'original_carrier_opened':False,'ELF_data_546B_read_only_after_explicit_scope_admission':True,
      'capture_privacy_scan_is_retained_parent_result_not_independent_actual_identity_proof':True,
      'opaque_initializer_read':False,'no_original_object_extent_or_ROM_callability_inferred':True},
   'unopened_carrier_guards_from_parent':list({x['path']:x for x in SKIPPED}.values()),
   'input_guards':list(GUARDS.values()),'target_ready':False,'target_compiled':False,'target_executed':False,
   'firmware_emulated':False,'network':False,'hardware':False,'parent_or_product_modified':False}
 prior=HERE/'evidence.json'
 if prior.exists():
  result['audit_observation_history']=json.loads(prior.read_text(encoding='utf-8')).get('audit_observation_history',[])
 if args.complete:
  old_host=read(OLD/'host-c.json')
  old_carriers={h for p,h in old_host['source_sha256'].items()if Path(p).suffix.lower()=='.bin'}
  assert RAW_SHA in old_carriers and len(old_carriers)==2
  KNOWN_CARRIERS.update(old_carriers)
  result['integration']=full_review(mod,cap,units)
  result['complete']=True
  result['phase']='R76 final staged-native review after10 terminal PASS receipts; no destination claim'
  result['input_guards']=list(GUARDS.values())
  result['unopened_carrier_guards_from_parent']=list({x['path']:x for x in SKIPPED}.values())
 (HERE/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({'complete':result['complete'],'unit_languages':2,'data_bytes_each':546,'providers_each':30,
                   'old_RO_each':1036,'metadata_countercases':6,'target_ready':False}))

if __name__=='__main__':main()
