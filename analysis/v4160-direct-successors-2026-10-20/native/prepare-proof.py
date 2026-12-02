"""Bind actual66 roots, shared storage, finite nested cases and literal domains."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def main():
 triage=ROOT.parent/'triage';review=ROOT.parent/'materialized-review';pins=[]
 def pin(path,expected=None):
  path=Path(path);digest=SHA(path.read_bytes());assert expected is None or digest==expected
  if not any(x['path']==str(path)for x in pins):pins.append(dict(path=str(path),sha256=digest))
  return digest
 tp=triage/'triage.json';rp=triage/'relationships.json';dp=review/'dispatch-proof.json';drp=review/'dispatch-relationships.json';lp=review/'review.json'
 pin(tp,'2ce13b7a42809facbb708b8b8c0d3c341c3e57c018e16e2ac267bcf40d0c90f6');pin(rp,'4ddf6a4ecd948bf2b4f629790cb493251192ef01d139e3f10cc8fc9e89c4e479');pin(dp,'005da8cfcea812c2aeef9729266a11cae25c7922f601050638756126dd415766');pin(drp,'61ff1c0bfa224463b223fd22d5a4420e4a7915b84e6f30fe6dae715a0dbe188c');pin(lp,'f69148b2eb0ce52faffce5a11e0caf45dddbed12e54bd941e3aea2768c874a39')
 t=json.loads(tp.read_text());r=json.loads(rp.read_text());d=json.loads(dp.read_text());dr=json.loads(drp.read_text());literal=json.loads(lp.read_text());source=Path(t['source']['path']).read_bytes()
 assert SHA(source)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert t['root_count']==66 and r['proposed_unique_new_bytes']==5800 and len(r['proposed_physical_fragments'])==67
 assert all(g['safe_bounded_capture_candidate']and not any(g[k]for k in['limits','unclosed_linear_boundary','existing_allocation_overlaps','instruction_overlap_sites','r2_mismatch_sites'])for g in t['graphs'])
 assert d['passed']and d['new_bytes']==2404 and d['new_instruction_count']==772 and not d['unknown_indirect']and literal['passed']
 pin(review/'inspect-dispatch.py','0e1b51db6c9aedd9268eec224500e2142ecc8f757de93d8aa2cdaa0ef5742258');assert d['inspect_script_sha256']=='0e1b51db6c9aedd9268eec224500e2142ecc8f757de93d8aa2cdaa0ef5742258'
 pin(review/'classify-materialized.py',literal['script_sha256']);pin(review/'raw-ledger.json',literal['raw_ledger_sha256'])
 basepath=Path(t['baseline_receipt']);pin(basepath,'86ca0554708a6f058d7d86caaf0c1c5c7828a93fcd3676c3264c0a74949ab84d');base=json.loads(basepath.read_text());obj=Path(t['baseline_actual_object']);pin(obj,'4ce1796cef520fb8c94b62e078ae3538a58745200cde038037a35f679a8051b4');pin(t['frontier_spec_path'],t['frontier_spec_sha256'])
 parser=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py';pin(parser);spec=importlib.util.spec_from_file_location('sealed_ELF_parser',parser);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host);elf=host.ELF(obj)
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
 for x in d['new_physical_ranges']:fragments.append(dict(originalVA=x['originalVA'],end_exclusive=x['end_exclusive'],bytes=x['bytes'],sha256=x['sha256'],instruction_starts=x['instruction_starts'],owner_entries=[],role='finite_dispatch_case_delta_not_original_function_extent'))
 for g in d['graphs']:graphs.append(dict(g,graph_kind='finite_table_case_CFG_stop_on_known_storage',source_graph='pinned_independent_nested_finite_dispatch_raw_and_r2'))
 nodes={}
 for graph in graphs:
  for node in graph['instructions']:
   if node['va']in nodes:assert nodes[node['va']]['raw_hex']==node['raw_hex']
   nodes[node['va']]=node
 covered=set()
 for fragment in fragments:
  a=fragment['originalVA'];end=fragment['end_exclusive'];region=set(range(a,end));assert not covered&region;covered|=region;assert SHA(source[a-0x8000:end-0x8000])==fragment['sha256']
  for old in base['allocations'].values():assert max(a,old['originalVA'])>=min(end,old['originalVA']+old['bytes'])
 assert covered=={v for i in nodes.values()for v in range(i['va'],i['va']+i['bytes'])}and len(covered)==8204 and len(fragments)==68
 tables=[]
 for table in d['tables']:
  va=table['base'];assert table['guard_domain']==[0,table['limit']]and not table.get('known_direct_guard_bypass_hits',[])
  assert all(row['ADD32_target_addend']==0 and row['target']==row['raw_pre_JR_address']and not row['target']&1 and(row['target']-va)&0xffffffff==row['raw_u32']for row in table['entries'])
  tables.append(dict(originalVA=va,bytes=table['bytes'],sha256=table['sha256'],address_symbol='__tsl9v4160_address_'+format(va,'x'),entries=table['entries'],consumer_PC=table['site'],finite_index_domain=table['guard_domain'],whole_original_object_extent_proved=False))
 assert len(tables)==5 and sum(x['bytes']for x in tables)==756 and sum(len(x['entries'])for x in tables)==189
 views=[]
 for row in literal['proved_readonly_carriers']:
  va=row['originalVA'];assert row['bytes']==len(row['index_domain'])and row['index_domain']==list(range(row['bytes']))and row['read_width']==1 and not row['overlap_current_allocations']
  assert SHA(source[va-0x8000:va-0x8000+row['bytes']])==row['sha256']
  views.append(dict(row,address_symbol='__tsl9v4160_address_'+format(va,'x'),proof_path=str(lp),proof_sha256=SHA(lp.read_bytes())))
 assert len(views)==4 and sum(x['bytes']for x in views)==61
 allregions=set(covered)
 for row in tables+views:
  region=set(range(row['originalVA'],row['originalVA']+row['bytes']));assert not allregions&region;allregions|=region
  for old in base['allocations'].values():assert max(row['originalVA'],old['originalVA'])>=min(row['originalVA']+row['bytes'],old['originalVA']+old['bytes'])
 fallthrough={}
 for pc,node in nodes.items():
  for target in node['successors']:
   if node['flow']!='direct_jump'and target==pc+node['bytes']and target in nodes:
    a=next(x for x in fragments if x['originalVA']<=pc<x['end_exclusive']);z=next(x for x in fragments if x['originalVA']<=target<x['end_exclusive'])
    if a is not z:fallthrough[pc,target]=dict(sourcePC=pc,target=target,source_bytes=node['bytes'],requires_original_VA_adjacency=True,arbitrary_fragment_layout_safe=False)
 remaining={x['originalPC']:x for x in r['indirect_transfer_inventory']if x['originalPC']!=0xe244};assert len(remaining)==7
 result=dict(t,schema='ID2966-successor66-and-nested-dispatch-native-CFG-v1',passed=True,evidence_pins=pins,root_count=66,entry_count=66,requested_entry_symbols=requested,appended_followup_roots=[],graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],physical_fragments=sorted(fragments,key=lambda x:x['originalVA']),total_captured_bytes=8204,baseline_real_symbols=real,prior_UND_role_evidence=prior,overlaps_with_baseline=[],sealed_triage_path=str(tp),sealed_triage_sha256=SHA(tp.read_bytes()),sealed_relationships_path=str(rp),sealed_relationships_sha256=SHA(rp.read_bytes()),root_local_hole_inventory=r['hole_inventory'],shared_storage_once=True,root_local_holes_not_zero_filled=True,indirect_transfer_sites=list(remaining.values()),remaining_indirect_transfer_sites=list(remaining.values()),finite_dispatch_proofs=[dict(path=str(dp),sha256=SHA(dp.read_bytes()),consumer_PC=row['site'],base=row['base'],bytes=row['bytes'],guard_PC=row['guard'],index_domain=row['guard_domain'],known_direct_guard_bypass_hits=row.get('known_direct_guard_bypass_hits',[]))for row in d['tables']],finite_case_relationships=dict(path=str(drp),sha256=SHA(drp.read_bytes())),tables=tables,literal_readonly_views=views,existing_code_views=[],preexisting_code_views_preserve_roles=dr['existing_code_views'],fixed_layout_fallthrough_contracts=list(fallthrough.values()),FUNC_extent_is_entry_actual_fragment_only=True,original_C_ABI_unproved=True)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(requested_entries=66,code=8204,relativeRO=756,literalRO=61,physical_code_fragments=68,relative_words=189,remaining_indirect=7,fixed_layout_fallthrough_edges=len(fallthrough))))
if __name__=='__main__':main()
