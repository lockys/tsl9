"""Actual84 roots plus necessary tails, finite cases and conditional source views."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def main():
 tr=ROOT.parent/'triage';rv=ROOT.parent/'materialized-review';pins=[]
 def pin(path,expected=None):
  path=Path(path);digest=SHA(path.read_bytes());assert expected is None or digest==expected,(path,digest,expected)
  if not any(x['path']==str(path)for x in pins):pins.append(dict(path=str(path),sha256=digest))
  return digest
 for name,digest in [('triage.json','5c3c9136562e62f98b2f8f4d257a4b5a87e71e635a085ff43bf445ae0fbc594b'),('relationships.json','264a5fcf95fd8858dd58120d60434bfdb38c747a5bbcc9bcdd022526b1405992'),('validation.json','adf799e6f24ce4c27b90d33a0e232a953fc5f90f76f8a331eae766ffcf5ede2b')]:pin(tr/name,digest)
 for name,digest in [('copy-source-proof.json','239bc1096bd43554712a6e09d7bb79d47ddd3a07ae5847ebc70fd1b02cc1477c'),('prove-copy-sources.py','3f2e77aea61d450e40c630e2be55429abd634945e06714821be6a3802c49065a'),('dispatch-proof.json','ec482c9abc31d95e23c250e54219355cf31d48bd711f3b98c31dfa532a371635'),('dispatch-relationships.json','0bd187422d23c56056f5a1de738428a85f5383817b83db28f60156f15137ff58'),('inspect-dispatch.py','1d42637bde318636900a4b337ff1b1eb9dcf16cb9043cf5f41df7ef2b71edb36')]:pin(rv/name,digest)
 t=json.loads((tr/'triage.json').read_text());r=json.loads((tr/'relationships.json').read_text());v=json.loads((tr/'validation.json').read_text());d=json.loads((rv/'dispatch-proof.json').read_text());dr=json.loads((rv/'dispatch-relationships.json').read_text());literal=json.loads((rv/'copy-source-proof.json').read_text());source=Path(t['source']['path']).read_bytes()
 assert SHA(source)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';assert t['root_count']==84 and r['proposed_unique_new_bytes']==2992 and len(r['proposed_physical_fragments'])==84 and v['passed']
 assert d['passed']and d['new_bytes']==56 and d['new_instruction_count']==20 and not d['unknown_indirect']and literal['passed']and literal['source_carrier_bytes']==296
 basepath=Path(t['baseline_receipt']);pin(basepath,'6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25');base=json.loads(basepath.read_text());obj=Path(t['baseline_actual_object']);pin(obj,'5d6b36e2c1ea29d3749b8e556f3f582ff8fff26499c5124ced31c0d8ab475524');pin(t['frontier_spec_path'],t['frontier_spec_sha256'])
 parser=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py';pin(parser);s=importlib.util.spec_from_file_location('ELF',parser);host=importlib.util.module_from_spec(s);s.loader.exec_module(host);elf=host.ELF(obj)
 real=[]
 for sym in elf.symbols:
  if sym['binding']!=1 or not 0<sym['index']<len(elf.sections):continue
  sec=elf.sections[sym['index']]['name']
  if sec in base['allocations']:real.append(dict(name=sym['name'],originalVA=base['allocations'][sec]['originalVA']+sym['value'],elf_type=sym['type'],size=sym['size'],section=sec,section_offset=sym['value']))
 prior={};exp=W/'experiments/tsl9-v4160-startup'
 for filename,digest in base['source_files'].items():
  if not filename.endswith('-plan.json'):continue
  path=exp/filename;pin(path,digest);plan=json.loads(path.read_text())
  for name,meta in plan.get('expected_undefined_symbols',{}).items():
   if name in t['prior_undefined_symbol_identity']and isinstance(meta,dict):prior.setdefault(name,[]).append(dict(plan_path=str(path),plan_sha256=digest,metadata={k:meta[k]for k in['originalVA','role','reference_roles']if k in meta}))
 graphs=[dict(g,outside_local_domain_targets=[x['target']for x in g['outside_local_domain_edges']])for g in t['graphs']];requested=[dict(originalVA=g['entry'],name=g['symbol'])for g in graphs]
 for va,size in [(0x10022,16),(0xf47e,82),(0xf9a4,72),(0x1805a,94)]:
  path=tr/('followup-'+format(va,'x')+'-triage.json');pin(path);f=json.loads(path.read_text());g=f['graph'];assert f['passed']and g['entry']==va and g['reachable_bytes']==size and not g['existing_allocation_overlaps']and f['overlap_original_roots_bytes']==0;graphs.append(dict(g,graph_kind='necessary_explicit_tail_or_new_mixed_body_capture',outside_local_domain_targets=[x['target']for x in g['outside_local_domain_edges']]));requested.append(dict(originalVA=va,name=g['symbol']))
 for g in d['graphs']:graphs.append(dict(g,graph_kind='necessary_finite_dispatch_case_CFG_stop_on_known'))
 nodes={}
 for g in graphs:
  for n in g['instructions']:
   if n['va']in nodes:assert nodes[n['va']]['raw_hex']==n['raw_hex']
   nodes[n['va']]=n
 covered={at for n in nodes.values()for at in range(n['va'],n['va']+n['bytes'])};assert len(covered)==3312
 # Coalesce only actually visited adjacent instructions; entry symbols remain distinct.
 entries={x['originalVA']for x in requested};fragments=[]
 for pc,n in sorted(nodes.items()):
  if not fragments or fragments[-1]['end_exclusive']!=pc or pc in entries:fragments.append(dict(originalVA=pc,end_exclusive=pc+n['bytes'],instruction_starts=[pc]))
  else:fragments[-1]['end_exclusive']=pc+n['bytes'];fragments[-1]['instruction_starts'].append(pc)
 for row in fragments:row.update(bytes=row['end_exclusive']-row['originalVA'],sha256=SHA(source[row['originalVA']-0x8000:row['end_exclusive']-0x8000]),role='actual_visited_instruction_union_entry_fragment_not_source_function_extent')
 assert len(fragments)==88;f=next(x for x in fragments if x['originalVA']==0x1805a);assert f['bytes']==150 and f['end_exclusive']==0x180f0
 g=next(g for g in graphs if g['entry']==0x1805a);g['preliminary_followup_reachable_bytes']=94;g['independently_proved_finite_case_delta_bytes']=56;g['instructions']=[nodes[pc]for pc in sorted(nodes)if 0x1805a<=pc<0x180f0];g['reachable_bytes']=150;g['hole_bytes']=0;g['span']=dict(start=0x1805a,end_exclusive=0x180f0,bytes=150,sha256=f['sha256']);g['reachable_ranges']=[dict(start=0x1805a,end_exclusive=0x180f0,bytes=150,sha256=f['sha256'])];g['finite_dispatch_domain_proof']=dict(path=str(rv/'dispatch-proof.json'),sha256=SHA((rv/'dispatch-proof.json').read_bytes()),consumer_PC=0x1808e)
 for x in fragments:
  for old in base['allocations'].values():assert max(x['originalVA'],old['originalVA'])>=min(x['end_exclusive'],old['originalVA']+old['bytes'])
 tables=[]
 for table in d['tables']:
  va=table['base'];assert table['guard_domain']==[0,5]and not table.get('known_direct_guard_bypass_hits',[]);assert all(row['ADD32_target_addend']==0 and row['target']==row['raw_pre_JR_address']and not row['target']&1 and(row['target']-va)&0xffffffff==row['raw_u32']for row in table['entries']);tables.append(dict(originalVA=va,bytes=table['bytes'],sha256=table['sha256'],address_symbol='__tsl9v4160_address_'+format(va,'x'),entries=table['entries'],consumer_PC=table['site'],finite_index_domain=table['guard_domain'],whole_original_object_extent_proved=False))
 assert len(tables)==1 and tables[0]['bytes']==24 and len(tables[0]['entries'])==6
 views=[]
 for row in literal['proofs']:
  va=row['originalVA'];assert row['bytes']==row['N']and not row['overlap_actual453'];assert SHA(source[va-0x8000:va-0x8000+row['bytes']])==row['sha256'];views.append(dict(row,address_symbol='__tsl9v4160_address_'+format(va,'x'),proof_path=str(rv/'copy-source-proof.json'),proof_sha256=SHA((rv/'copy-source-proof.json').read_bytes()),conditional_read_domain=True,actual_RAM_or_ABI_proved=False))
 assert len(views)==3 and sum(x['bytes']for x in views)==296
 allocated=set(covered)
 for row in tables+views:
  region=set(range(row['originalVA'],row['originalVA']+row['bytes']));assert not region&allocated;allocated|=region
  for old in base['allocations'].values():assert max(row['originalVA'],old['originalVA'])>=min(row['originalVA']+row['bytes'],old['originalVA']+old['bytes'])
 fallthrough=[]
 for pc,n in nodes.items():
  for target in n['successors']:
   if n['flow']!='direct_jump'and target==pc+n['bytes']and target in nodes:
    a=next(x for x in fragments if x['originalVA']<=pc<x['end_exclusive']);z=next(x for x in fragments if x['originalVA']<=target<x['end_exclusive'])
    if a is not z:fallthrough.append(dict(sourcePC=pc,target=target,source_bytes=n['bytes'],source_raw_hex=n['raw_hex'],requires_original_VA_adjacency=True,arbitrary_fragment_layout_safe=False))
 remaining=[dict(originalPC=pc,flow=n['flow'],raw_hex=n['raw_hex'],pointer_target_and_ABI_unknown=True)for pc,n in sorted(nodes.items())if n['flow']in['indirect_call','indirect_tail']and pc!=0x1808e];assert {x['originalPC']for x in remaining}=={0x8e86,0xf498}
 result=dict(t,schema='ID2966-direct-frontier84-and-necessary-finite-code-CFG-v1',passed=True,evidence_pins=pins,root_count=84,entry_count=88,requested_entry_symbols=requested,appended_followup_roots=[0x10022,0xf47e,0xf9a4,0x1805a],graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],physical_fragments=fragments,total_captured_bytes=3312,baseline_real_symbols=real,prior_UND_role_evidence=prior,required_existing_code_storage=v['required_existing_code_storage'],old_reused_bytes=0,overlaps_with_baseline=[],sealed_triage_path=str(tr/'triage.json'),sealed_triage_sha256=SHA((tr/'triage.json').read_bytes()),sealed_relationships_path=str(tr/'relationships.json'),sealed_relationships_sha256=SHA((tr/'relationships.json').read_bytes()),root_local_hole_inventory=r['hole_inventory'],shared_storage_once=True,root_local_holes_not_zero_filled=True,remaining_indirect_transfer_sites=remaining,finite_dispatch_proofs=[dict(path=str(rv/'dispatch-proof.json'),sha256=SHA((rv/'dispatch-proof.json').read_bytes()),consumer_PC=0x1808e,base=0x1ab04,bytes=24,index_domain=[0,5],known_direct_guard_bypass_hits=[])],tables=tables,literal_readonly_views=views,existing_code_views=[],preexisting_code_views_preserve_roles=dr['existing_code_views'],fixed_layout_fallthrough_contracts=fallthrough,FUNC_extent_is_entry_actual_fragment_only=True,original_C_ABI_unproved=True,coalesced_1805A_visited_union=dict(originalVA=0x1805a,bytes=150,preliminary_body_bytes=94,independently_proved_case_delta_bytes=56,no_span_hole_fill=True),unprovided_1AB58_base_and_1AAE8_obligations_preserved=True)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(entries=88,code=3312,RO=320,code_fragments=88,relative_words=6,literalviews=3,remainingindirect=2,fallthrough=len(fallthrough))))
if __name__=='__main__':main()
