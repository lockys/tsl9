"""Native input union:49 actual roots,4 identity-preserving followups,finite cases."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def main():
 triage=ROOT.parent/'triage';review=ROOT.parent/'materialized-review';pins=[]
 def pin(path,expected=None):
  path=Path(path);digest=SHA(path.read_bytes());assert expected is None or digest==expected,(path,digest,expected)
  if not any(x['path']==str(path)for x in pins):pins.append(dict(path=str(path),sha256=digest))
  return digest
 tp=triage/'triage.json';rp=triage/'relationships.json';vp=triage/'validation.json';dp=review/'dispatch-proof.json';drp=review/'dispatch-relationships.json';lp=review/'readonly-proof.json'
 pin(tp,'1f242afd2cc6bee91eab7c875471f8a5d60d1063ebcbb25371ea27e7dcb4fe04');pin(rp,'90bdf5572b90b37bee84cb2392a3da3d8ac7a4e778fa8d42cf91403e12dde178');pin(vp,'1fc2796fcc3f950b95780f8b1bb22a0476531a68418682464c024e3b3cf9dbca')
 # Independent reviewer seals these files; both their seal and input hashes are checked.
 for path,digest in [(dp,'64197055c2d21571476aa8b22e0e5e765b758f7558fab1bbb4d80dc6fc858255'),(drp,'fdd3319c993de4476c9810d1f975db2c8ec487a01afddaa258e23a0e08a58b62'),(lp,'e200696628705617732a3bd68c22178954ecb593370171ebad77a31e3436b662'),(review/'inspect-dispatch.py','999df7a6da44d8c38bf9b37fee7e0504f8abd22bf26d30bc83b3350f626cbf6d')]:pin(path,digest)
 t=json.loads(tp.read_text());r=json.loads(rp.read_text());v=json.loads(vp.read_text());d=json.loads(dp.read_text());dr=json.loads(drp.read_text());literal=json.loads(lp.read_text());source=Path(t['source']['path']).read_bytes()
 assert SHA(source)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert t['root_count']==49 and r['proposed_unique_new_bytes']==3504 and len(r['proposed_physical_fragments'])==50 and v['passed']
 assert d['passed']and d['new_bytes']==3408 and d['new_instruction_count']==1391 and not d['unknown_indirect']and literal['passed']and literal['readonly_bytes']==56
 assert d['inspect_script_sha256']==pin(review/'inspect-dispatch.py')
 pin(review/'prove-readonly.py',literal['script_sha256'])
 basepath=Path(t['baseline_receipt']);pin(basepath,'55ce65555d340f7d82b766c4ee2bc962f909fe7f26416b36d788faef5169d546');base=json.loads(basepath.read_text());obj=Path(t['baseline_actual_object']);pin(obj,'4f3c17ada935b9a5f9b7a843dc545814d57ef603c5d8a4035e8b4adf7775b017');pin(t['frontier_spec_path'],t['frontier_spec_sha256'])
 parser=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py';pin(parser);spec=importlib.util.spec_from_file_location('ELF',parser);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host);elf=host.ELF(obj)
 real=[]
 for sym in elf.symbols:
  if sym['binding']!=1 or not 0<sym['index']<len(elf.sections):continue
  section=elf.sections[sym['index']]['name']
  if section in base['allocations']:real.append(dict(name=sym['name'],originalVA=base['allocations'][section]['originalVA']+sym['value'],elf_type=sym['type'],size=sym['size'],section=section,section_offset=sym['value']))
 prior={};experiment=W/'experiments/tsl9-v4160-startup'
 for filename,digest in base['source_files'].items():
  if not filename.endswith('-plan.json'):continue
  path=experiment/filename;pin(path,digest);plan=json.loads(path.read_text())
  for name,meta in plan.get('expected_undefined_symbols',{}).items():
   if name in t['prior_undefined_symbol_identity']and isinstance(meta,dict):prior.setdefault(name,[]).append(dict(plan_path=str(path),plan_sha256=digest,metadata={k:meta[k]for k in['originalVA','role','reference_roles']if k in meta}))
 graphs=[dict(g,outside_local_domain_targets=[x['target']for x in g['outside_local_domain_edges']])for g in t['graphs']];requested=[dict(originalVA=g['entry'],name=g['symbol'])for g in graphs]
 fragments=[dict(originalVA=x['start'],end_exclusive=x['end_exclusive'],bytes=x['bytes'],sha256=x['sha256'],instruction_starts=x['instruction_starts'],owner_entries=x['owner_entries'],role='entry_fragment'if x['start']in{g['entry']for g in graphs}else'shared_or_cold_fragment')for x in r['proposed_physical_fragments']]
 for va,expected in [(0xd810,88),(0x954e,110),(0x95bc,82),(0xfe08,20)]:
  path=triage/('followup-'+format(va,'x')+'-triage.json');pin(path);f=json.loads(path.read_text());g=f['graph'];assert f['passed']and g['entry']==va and g['reachable_bytes']==expected and not g['hole_bytes']and not g['existing_allocation_overlaps']and f['overlap_original49_bytes']==0
  graphs.append(dict(g,outside_local_domain_targets=[x['target']for x in g['outside_local_domain_edges']],graph_kind='necessary_new_direct_use_existing_NOTYPE_identity'))
  requested.append(dict(originalVA=va,name=g['symbol']))
  for x in g['reachable_ranges']:fragments.append(dict(originalVA=x['start'],end_exclusive=x['end_exclusive'],bytes=x['bytes'],sha256=x['sha256'],instruction_starts=[n['va']for n in g['instructions']if x['start']<=n['va']<x['end_exclusive']],owner_entries=[va],role='necessary_opaque_identity_body_capture'))
 for x in d['new_physical_ranges']:fragments.append(dict(originalVA=x['originalVA'],end_exclusive=x['end_exclusive'],bytes=x['bytes'],sha256=x['sha256'],instruction_starts=x['instruction_starts'],owner_entries=[],role='finite_dispatch_case_delta_not_original_function_extent'))
 for g in d['graphs']:graphs.append(dict(g,graph_kind='finite_case_CFG_stop_on_known_storage'))
 allnodes={}
 for graph in graphs:
  for node in graph['instructions']:
   if node['va']in allnodes:assert allnodes[node['va']]['raw_hex']==node['raw_hex']
   allnodes[node['va']]=node
 covered=set()
 for x in fragments:
  a=x['originalVA'];z=x['end_exclusive'];region=set(range(a,z));assert not covered&region;covered|=region;assert SHA(source[a-0x8000:z-0x8000])==x['sha256']
  for old in base['allocations'].values():assert max(a,old['originalVA'])>=min(z,old['originalVA']+old['bytes'])
 nodes={pc:n for pc,n in allnodes.items()if pc in covered};oldnodes={pc:n for pc,n in allnodes.items()if pc not in covered}
 assert set(oldnodes)=={pc for pc,n in oldnodes.items()if 0xad48<=pc<0xadb8}
 assert covered=={v for n in nodes.values()for v in range(n['va'],n['va']+n['bytes'])}and len(covered)==7212 and len(fragments)==56
 tables=[]
 for table in d['tables']:
  va=table['base'];assert table['guard_domain']==[0,252]and not table.get('known_direct_guard_bypass_hits',[])
  assert all(row['ADD32_target_addend']==0 and row['target']==row['raw_pre_JR_address']and not row['target']&1 and(row['target']-va)&0xffffffff==row['raw_u32']for row in table['entries'])
  tables.append(dict(originalVA=va,bytes=table['bytes'],sha256=table['sha256'],address_symbol='__tsl9v4160_address_'+format(va,'x'),entries=table['entries'],consumer_PC=table['site'],finite_index_domain=table['guard_domain'],whole_original_object_extent_proved=False))
 assert len(tables)==1 and tables[0]['bytes']==1012 and len(tables[0]['entries'])==253
 views=[]
 for row in literal['proofs']:
  va=row['originalVA'];assert row['read_width']==1 and not row['overlap_current_allocations'];assert SHA(source[va-0x8000:va-0x8000+row['bytes']])==row['sha256'];views.append(dict(row,address_symbol='__tsl9v4160_address_'+format(va,'x'),proof_path=str(lp),proof_sha256=SHA(lp.read_bytes())))
 assert len(views)==4 and sum(x['bytes']for x in views)==56
 allregions=set(covered)
 for x in tables+views:
  region=set(range(x['originalVA'],x['originalVA']+x['bytes']));assert not allregions&region;allregions|=region
  for old in base['allocations'].values():assert max(x['originalVA'],old['originalVA'])>=min(x['originalVA']+x['bytes'],old['originalVA']+old['bytes'])
 oldview=next(row for row in dr['target_identities']if row['target']==0xfd6a);bv=oldview['boundary_CFG_evidence'];pin(bv['path'],bv['sha256']);boundary=json.loads(Path(bv['path']).read_text());owner=bv['matching_rows'][0]['owner_root'];raw=next(n for g in boundary['graphs']if g['entry']==owner for n in g['instructions']if n['va']==0xfd6a);assert raw['raw_hex']=='8d47'
 codeview=dict(name='__tsl9v4160_existing_code_fd6a',section=oldview['section'],originalVA=0xfd6a,offset=0,type=0,elf_type=0,size=0,role='existing_code_section_relative_view_no_storage',boundary_cfg_module='post-table-code',boundary_cfg_sha256=bv['sha256'],boundary_root_originalVA=owner,boundary_raw_hex='8d47',original_section_sha256=oldview['whole_existing_section']['sha256'],allocate_new_storage=False)
 fallthrough={}
 for pc,n in nodes.items():
  for target in n['successors']:
   if n['flow']!='direct_jump'and target==pc+n['bytes']and target in nodes:
    a=next(x for x in fragments if x['originalVA']<=pc<x['end_exclusive']);z=next(x for x in fragments if x['originalVA']<=target<x['end_exclusive'])
    if a is not z:fallthrough[pc,target]=dict(sourcePC=pc,target=target,source_bytes=n['bytes'],source_raw_hex=n['raw_hex'],requires_original_VA_adjacency=True,arbitrary_fragment_layout_safe=False)
   elif n['flow']!='direct_jump'and target==pc+n['bytes']and target in oldnodes:raise AssertionError('unexpected new-to-old fallthrough; explicit contract needed')
 remaining={x['originalPC']:x for x in r['indirect_transfer_inventory']if x['originalPC']!=0x1564e};assert len(remaining)==5
 result=dict(t,schema='ID2966-direct-followup49-plus-necessary-bodies-finite-dispatch-CFG-v1',passed=True,evidence_pins=pins,root_count=49,entry_count=53,requested_entry_symbols=requested,appended_followup_roots=[0xd810,0x954e,0x95bc,0xfe08],graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],old_reused_instructions=[oldnodes[pc]for pc in sorted(oldnodes)],old_reused_bytes=112,physical_fragments=sorted(fragments,key=lambda x:x['originalVA']),total_captured_bytes=7212,baseline_real_symbols=real,prior_UND_role_evidence=prior,required_existing_code_storage=v['required_existing_code_storage'],overlaps_with_baseline=[],sealed_triage_path=str(tp),sealed_triage_sha256=SHA(tp.read_bytes()),sealed_relationships_path=str(rp),sealed_relationships_sha256=SHA(rp.read_bytes()),root_local_hole_inventory=r['hole_inventory'],shared_storage_once=True,root_local_holes_not_zero_filled=True,remaining_indirect_transfer_sites=list(remaining.values()),finite_dispatch_proofs=[dict(path=str(dp),sha256=SHA(dp.read_bytes()),consumer_PC=0x1564e,base=0x1a6f4,bytes=1012,index_domain=[0,252],known_direct_guard_bypass_hits=[])],tables=tables,literal_readonly_views=views,existing_code_views=[codeview],preexisting_code_views_preserve_roles=dr['existing_code_views'],fixed_layout_fallthrough_contracts=list(fallthrough.values()),FUNC_extent_is_entry_actual_fragment_only=True,original_C_ABI_unproved=True)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(entries=53,code=7212,RO=1068,fragments=56,newoldview=1,remainingindirect=5,fixedlayoutfallthrough=len(fallthrough))))
if __name__=='__main__':main()
