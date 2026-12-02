"""Admission evidence for finite original word views, without producing native code."""
from pathlib import Path
from collections import Counter
import argparse, copy, hashlib, json, runpy, struct

HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
ELFP=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
assert hashlib.sha256(ELFP.read_bytes()).hexdigest()=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e'
ELF=runpy.run_path(str(ELFP))['ELF32']
OLD=W/'apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/rom-gatt-contract'
assert hashlib.sha256((OLD/'check-contract.py').read_bytes()).hexdigest()=='557b361eba6749c401933257349529afba344b96e6746141ab6f8b52542bf95c'
h=runpy.run_path(str(OLD/'check-contract.py'));pin=h['pin'];verify_seal=h['verify_seal'];FW=h['FW'];SEG=h['SEG']
CENTRAL=W/'apk-analysis/tsl9-v4160-contract-audit-2026-10-21/central-callbacks'
RECEIPT=W/'experiments/tsl9-v4160-startup/build/callback-address-bindings-0b4a6ce2f7784943addbbae92d816c61/verification.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
TARGETS={0x8b90:'__tsl9v4160_residual_code_8b90',0x85c8:'__tsl9v4160_residual_code_85c8',0x888c:'__tsl9v4160_gatt_code_888c',0x10d30:'__tsl9v4160_residual_entry_10d30',0x10d2e:'__tsl9v4160_residual_entry_10d2e',0x10c36:'__tsl9v4160_residual_entry_10c36',0x11544:'__tsl9v4160_reachable_code_11544',0x10c34:'__tsl9v4160_residual_entry_10c34'}
RECORDS=[(0x19de0,'__tsl9v4160_address_19de0',[0x8b90,0,0x85c8],0x887a),(0x19dfc,'__tsl9v4160_address_19dfc',[0,0x888c,0],0x8fbc),(0x1a668,'__tsl9v4160_conditional_address_1a668',[0x10d30,0x10d2e,0],0x1237a),(0x1a674,'__tsl9v4160_conditional_address_1a674',[0x10c36,0x11544,0x10c34],0x12372)]
def rd(p):return json.loads(p.read_bytes())
def pair(f,pc):
 u,v=struct.unpack_from('<II',f,pc-0x8000);reg=(u>>7)&31
 assert u&127==0x17 and v&0x707f==0x13 and(v>>15)&31==reg and(v>>7)&31==reg
 i=v>>20;i-=4096 if i&2048 else 0
 return dict(HI_PC=pc,LOW_PC=pc+4,register=reg,raw_hex=f[pc-0x8000:pc-0x8000+8].hex(),target=(pc+(u&0xfffff000)+i)&0xffffffff)
def provider_ok(p):
 assert p['binding']==1 and p['elf_type']==0 and p['size']==0 and p['symbol_offset']==p['target_offset']==0
 assert 0<p['symbol_section_index']<0xff00 and p['symbol_section_index']==p['section_index']
 assert p['section_type']==1 and p['flags']==6 and p['section_originalVA']==p['originalVA'] and p['section_bytes']>0
 assert p['source_bytes_match'] and p['witness_symbol_value']==p['originalVA']
def proposal_ok(items):
 assert len(items)==4
 ranges=[]
 for row,(va,name,words,pc)in zip(items,RECORDS):
  assert row['originalVA']==va and row['bytes']==12 and row['words']==words
  assert row['canonical_address_label']==dict(name=name,elf_type=0,size=0,section_offset=0,address_only=True)
  assert row['private_OBJECT']['elf_type']==1 and row['private_OBJECT']['size']==12
  assert row['flags']==2 and row['section_type']==1 and row['alignment']==4
  assert row['relocations']==[] and row['word_policy']=='fixed-originalVA-raw32-no-rebase'
  assert row['raw_hex']==struct.pack('<3I',*words).hex()
  ranges.append((va,va+12))
 assert all(a[1]<=b[0]for a,b in zip(sorted(ranges),sorted(ranges)[1:]))

def derive():
 f=FW.read_bytes();b=SEG.read_bytes();assert sha(f)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert sha(b)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'
 seals=[verify_seal(OLD/'seal.json'),verify_seal(CENTRAL/'seal.json')]
 assert sha(RECEIPT.read_bytes())=='4902657856615eb9ce94db4c88e93c8d462441067505c1256e7035dce44f77be'
 r=rd(RECEIPT);assert r['passed'];alloc=r['allocations'];assert len(alloc)==660
 providers={};mode_pins={};e=None
 for mode,m in r['modes'].items():
  op=Path(m['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf';ee=ELF(op);ww=ELF(wp)
  assert sha(ee.raw)==m['integrated_sha256'] and sha(ww.raw)==m['numeric_witness_sha256']
  assert len(ee.und())==13 and sorted(ee.und())==sorted(m['undefined_symbols']) and len(ee.relocations)==8280
  assert len([s for s in ee.sections if s['flags']&2 and s['size']])==660
  got={}
  for va,name in TARGETS.items():
   owners=[(n,a)for n,a in alloc.items()if a['originalVA']<=va<a['originalVA']+a['bytes']];assert len(owners)==1
   sn,a=owners[0];s=ee.bysection[sn];ws=ww.bysection[sn];sym=ee.symbol(name);wy=ww.symbol(name)
   assert sym['index']==s['index'] and wy['index']==ws['index'] and ws['address']==a['originalVA']
   source=f[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
   p=dict(name=name,originalVA=va,section=sn,section_originalVA=a['originalVA'],section_bytes=a['bytes'],target_offset=va-a['originalVA'],section_type=s['type'],flags=s['flags'],alignment=s['align'],binding=sym['binding'],elf_type=sym['type'],size=sym['size'],symbol_offset=sym['value'],witness_symbol_value=wy['value'],original_entry_raw_hex=f[va-0x8000:va-0x8000+4].hex(),source_sha256=sha(source),witness_section_sha256=sha(ws['data']),source_bytes_match=ws['data']==source)
   p.update(symbol_section_index=sym['index'],section_index=s['index'])
   provider_ok(p);got[str(va)]=p
  if providers:assert got==providers
  else:providers=got;e=ee
  mode_pins[mode]=dict(object=pin(op),numeric_witness=pin(wp),allocations=660,RELA=8280,UND=13,code_targets_verified=8)
 assert mode_pins['c']['object']['sha256']==mode_pins['cpp']['object']['sha256'] and mode_pins['c']['numeric_witness']['sha256']==mode_pins['cpp']['numeric_witness']['sha256']
 items=[]
 for va,name,words,pc in RECORDS:
  raw=f[va-0x8000:va-0x8000+12];assert list(struct.unpack('<3I',raw))==words
  overlaps=[n for n,a in alloc.items()if va<a['originalVA']+a['bytes'] and a['originalVA']<va+12];assert not overlaps
  refs=[x for x in e.relocations if x['symbol']['name']==name];assert len(refs)==1
  hi=refs[0];assert hi['type']==23 and hi['addend']==0 and alloc[hi['section']]['originalVA']+hi['offset']==pc
  lows=[x for x in e.relocations if x['type']in(24,25)and x['symbol']['index']==e.bysection[hi['section']]['index']and x['symbol']['value']==hi['offset']]
  assert len(lows)==1 and lows[0]['type']==24 and lows[0]['addend']==0 and lows[0]['offset']==hi['offset']+4
  assert pair(f,pc)['target']==va and e.symbol(name)['index']==0
  pointer_words=[]
  for i,value in enumerate(words):
   pointer_words.append(dict(index=i,original_word_address=va+4*i,raw_u32=value,null=value==0,provider=providers[str(value)]if value else None,optional_symbolic_alternative=None if value==0 else dict(type=1,name='R_RISCV_32',target=TARGETS[value],addend=0,ET_REL_initial_word=0,final_originalVA_word=value)))
  items.append(dict(originalVA=va,end_exclusive=va+12,bytes=12,raw_hex=raw.hex(),sha256=sha(raw),words=words,flags=2,section_type=1,alignment=4,section='.rodata.tsl9v4160.observed_record_view_'+format(va,'x'),private_OBJECT=dict(name='__tsl9v4160_observed_record_words_'+format(va,'x'),elf_type=1,size=12,section_offset=0),canonical_address_label=dict(name=name,elf_type=0,size=0,section_offset=0,address_only=True),word_policy='fixed-originalVA-raw32-no-rebase',relocations=[],old_allocated_overlap=overlaps,current_canonical_references=dict(all_relocations_to_this_name=1,HI=dict(section=hi['section'],offset=hi['offset'],type=23,addend=0),own_LOW=dict(section=lows[0]['section'],offset=lows[0]['offset'],type=24,addend=0),raw=pair(f,pc)),pointer_words=pointer_words,original_whole_object_extent_proved=False,original_ROM_maximum_read_extent_proved=False))
 proposal_ok(items)
 critical={0x45b38:'ae84',0x45b3a:'b28a',0x45b3c:'368a',0x45b3e:'ba89',0x45bae:'83a707ff',0x45bb2:'9c47',0x45bb4:'d5db',0x45bb6:'ce86',0x45bb8:'5286',0x45bba:'d685',0x45bbc:'2685',0x45bbe:'8297'}
 for pc,raw in critical.items():assert b[pc-0x40000:pc-0x40000+len(bytes.fromhex(raw))].hex()==raw
 new_window=h['snapshot'](SEG,0x40000,0x45b2a,0x45bd6,'new role-record field+8 conditional invocation')
 negatives=[]
 for tag in('pointer_word_changed','null_became_pointer','truncated12to11','extended12to13','ABS_or_external_alias','FUNC_type','nonzero_address_size','writable_view','record_overlap','rebase_without_pointer_update'):
  bad=copy.deepcopy(items)
  if tag=='pointer_word_changed':bad[0]['words'][0]=0x8b92
  elif tag=='null_became_pointer':bad[0]['words'][1]=0x8b90
  elif tag=='truncated12to11':bad[0]['bytes']=11
  elif tag=='extended12to13':bad[0]['bytes']=13
  elif tag=='ABS_or_external_alias':bad[0]['canonical_address_label']['section_offset']='ABS'
  elif tag=='FUNC_type':bad[0]['canonical_address_label']['elf_type']=2
  elif tag=='nonzero_address_size':bad[0]['canonical_address_label']['size']=12
  elif tag=='writable_view':bad[0]['flags']=3
  elif tag=='record_overlap':bad[3]['originalVA']=bad[2]['originalVA']+8
  else:bad[0]['originalVA']+=0x1000
  try:proposal_ok(bad)
  except AssertionError:negatives.append(dict(case=tag,rejected=True,fixture='host proposal metadata, no new ELF compiled'))
  else:raise AssertionError('bad finite-view admission accepted')
 for tag,change in [('target_ABS',{'symbol_section_index':0xfff1}),('target_FUNC',{'elf_type':2}),('target_wrong_offset',{'symbol_offset':2}),('target_wrong_VA',{'witness_symbol_value':0x8b92})]:
  p=copy.deepcopy(providers[str(0x8b90)]);p.update(change)
  try:provider_ok(p)
  except AssertionError:negatives.append(dict(case=tag,rejected=True,fixture='actual provider metadata copy mutated in host memory'))
  else:raise AssertionError('bad code provider accepted')
 return dict(schema='ID2966-finite-record-view-storage-admission-v1',passed=True,admission_supported=True,blocking_findings=[],scope='storage/address identity and fixed original words only; no native component generated',source_files=[pin(p)for p in(FW,SEG,ELFP,OLD/'check-contract.py')],source_proof_seals=seals,receipt=pin(RECEIPT),actual_modes=mode_pins,actual_UND=sorted(e.und()),record_views=items,totals=dict(new_RO_bytes=48,new_allocations=4,nonzero_words=8,null_words=4,new_RELA_for_recommended_fixed_word_policy=0),
 reference_read_domains=[dict(originalVA=0x19de0,field_offsets=[0,4,8],width=4,evidence=['prior rom-gatt report state/RSSI paths','new45BB2 field+8'],conditional_union=[0,12]),dict(originalVA=0x19dfc,field_offsets=[0,4,8],width=4,evidence=['prior rom-gatt report read/write/authorization paths'],conditional_union=[0,12]),dict(originalVA=0x1a668,field_offsets=[0,4,8],width=4,evidence=['sealed central callback proof a1_consumers'],conditional_union=[0,12]),dict(originalVA=0x1a674,field_offsets=[0,4,8],width=4,evidence=['sealed central callback proof a2_consumers'],conditional_union=[0,12])],
 new_role_field8=dict(saved_pointer_address=0x20002ff0,pointer_load_PC=0x45bae,field_load_PC=0x45bb2,field_offset=8,width=4,transfer_PC=0x45bbe,argument_provenance=['a0=entrya1 saved s1','a1=entrya2 saved s5','a2=entrya3 saved s4','a3=entrya4 saved s3'],guard='prior mapped lookup nonnull and byte+12!=8, s6==0; loaded callback!=0',record_pointer_null_guard_present_in_this_local_load_sequence=False,conditional_requirement='saved record pointer must already be nonzero/readable; only loaded function gets local zero guard',new_source_window=new_window,critical_raw=[dict(PC=k,raw_hex=v)for k,v in critical.items()],historical_prior_limit='previous sealed scope had not traced this third field; only this new scope adds the evidence'),
 parent_combination_constraint=dict(related_unallocated_span=[0x1a636,0x1a680],required_nonoverlapping_partition=[[0x1a636,0x1a668],[0x1a668,0x1a674],[0x1a674,0x1a680]],bytes=[50,12,12],meaning='if parent adds a broader observed read-domain carrier, it must subtract both high record views; that proposed carrier is not generated or admitted here'),
 alternative_symbolic_policy=dict(optional=True,new_R_RISCV_32_records=8,all_pointer_initial_words_zero=True,all_addends_zero=True,null_word_records=0,required='exact Counter of8 R32 to the pinned true private code anchors; final fixed-layout words equal original; never add a symbol to an already nonzero raw word'),negative_cases=negatives,
 limits=dict(storage_view_is_original_C_wholeobject=False,candidate_read_union_is_original_ROM_extent=False,physical_original_resident_identity_proved=False,actual_callback_invocation_proved=False,record_immutability_or_lifetime_proved=False,global_alias_closed=False,function_ABI_proved=False,storage_address_binding_does_not_close_runtime_contract=True,general_rebase_supported=False,file_or_LOAD_padding_is_source_storage=False,all_named_references_scope='actual current660 ELF relocation symbols only; no global exclusion of derived pointers or transitive opaque reads'),target_executed=False,emulation=False,network=False,hardware=False,native_modified=False,D_modified=False,OTA_ready=False,script_sha256=sha(Path(__file__).read_bytes()))

def main():
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.write!=a.check
 r=derive();raw=(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode()
 if a.write:
  assert not(HERE/'seal.json').exists();(HERE/'report.json').write_bytes(raw)
 else:
  assert(HERE/'report.json').read_bytes()==raw
  if(HERE/'seal.json').exists():verify_seal(HERE/'seal.json')
 print(json.dumps(dict(passed=True,readonly=a.check,baseline_allocations=660,baseline_UND=13,views=4,bytes=48,targets=8,null_words=4,negative_cases=len(r['negative_cases']))))
if __name__=='__main__':main()
