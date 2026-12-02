"""Promote sealed69 and separately proved1069E into nonoverlapping fragments."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True

def main():
 folder=W/'apk-analysis/tsl9-v4160-post-table-direct-triage-2026-10-20';pins=[]
 def pin(path,expected=None):
  path=Path(path);digest=SHA(path.read_bytes());assert expected is None or expected==digest
  if not any(x['path']==str(path)for x in pins):pins.append(dict(path=str(path),sha256=digest))
  return digest
 tp=folder/'triage.json';rp=folder/'relationships.json';fp=folder/'followup-1069e-triage.json'
 pin(tp,'9a215f393bfec8e0242c4da72342d07b6d7f848cb3d5ad20cfce45eb51d18a80');pin(rp,'9b995598622e39a9c98f5ccee1ee34106c6607b6383b2199d0d5372e31f4329e');pin(fp,'3299b501c130184f8984ca7350eaa803cd74b2b274153711b19f0496eaaa0353')
 t=json.loads(tp.read_text());r=json.loads(rp.read_text());f=json.loads(fp.read_text());b=Path(t['source']['path']).read_bytes();assert SHA(b)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert t['root_count']==69 and r['proposed_unique_new_bytes']==12434 and len(r['proposed_physical_fragments'])==77
 assert not t['pairwise_reachable_overlaps']and all(g['safe_bounded_capture_candidate']and not g['limits']and not g['unclosed_linear_boundary']and not g['existing_allocation_overlaps']for g in t['graphs'])
 assert f['passed']and f['graph']['reachable_bytes']==34 and not f['old226_storage_overlaps']and not f['new69_reachable_overlaps']
 basepath=Path(t['baseline_receipt']);pin(basepath,'f00e6bfa2153423a262544d03642b7b290b87fe5328295d1b2f7b0d4e550f360');base=json.loads(basepath.read_text())
 obj=Path(t['baseline_actual_object']);pin(obj,'6e588f4185a508d00c9eb3486b55182e78804f816bd30700fdfc6a45fa084981')
 specpath=Path(t['frontier_spec_path']);pin(specpath,t['frontier_spec_sha256'])
 parser=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py';pin(parser)
 spec=importlib.util.spec_from_file_location('sealed_ELF_parser',parser);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host);elf=host.ELF(obj)
 real=[]
 for s in elf.symbols:
  if s['binding']!=1 or not 0<s['index']<len(elf.sections):continue
  section=elf.sections[s['index']]['name']
  if section in base['allocations']:real.append(dict(name=s['name'],originalVA=base['allocations'][section]['originalVA']+s['value'],elf_type=s['type'],size=s['size'],section=section,section_offset=s['value']))
 prior_roles={};experiment=W/'experiments/tsl9-v4160-startup'
 for name,digest in base['source_files'].items():
  if not name.endswith('-plan.json'):continue
  path=experiment/name;pin(path,digest);plan=json.loads(path.read_text())
  for symbol,meta in plan.get('expected_undefined_symbols',{}).items():
   if symbol in t['prior_undefined_symbol_identity']and isinstance(meta,dict):prior_roles.setdefault(symbol,[]).append(dict(plan_path=str(path),plan_sha256=digest,metadata={k:meta[k]for k in['originalVA','role','reference_roles']if k in meta}))
 graphs=[]
 for g in t['graphs']:graphs.append(dict(g,outside_local_domain_targets=[x['target']for x in g['outside_local_domain_edges']],source_graph='sealed_actual_ELF_direct_identity_raw_bits_and_r2'))
 fg=f['graph'];span=dict(fg['span'],sha256=SHA(b[0x1069e-0x8000:0x106c0-0x8000]))
 graphs.append(dict(fg,symbol='__tsl9v4160_address_1069e',span=span,safe_bounded_capture_candidate=True,outside_local_domain_targets=[],existing_allocation_overlaps=[],source_graph='separate_sealed_original_materialized_identity_now_direct_raw_bits_and_r2',incoming_new_raw_direct_uses=f['incoming_new_raw_direct_uses']))
 fragments=[dict(originalVA=x['start'],end_exclusive=x['end_exclusive'],bytes=x['bytes'],sha256=x['sha256'],owner_entries=x['owner_entries'],instruction_starts=x['instruction_starts'],role='entry_fragment'if x['start']in{g['entry']for g in graphs}else'cold_fragment')for x in r['proposed_physical_fragments']]
 fragments.append(dict(originalVA=0x1069e,end_exclusive=0x106c0,bytes=34,sha256=span['sha256'],owner_entries=[0x1069e],instruction_starts=[i['va']for i in fg['instructions']],role='entry_fragment'))
 fragments.sort(key=lambda x:x['originalVA']);graphs.sort(key=lambda x:x['entry']);covered=set()
 for x in fragments:
  region=set(range(x['originalVA'],x['end_exclusive']));assert not covered&region;covered|=region
  for old in base['allocations'].values():assert max(x['originalVA'],old['originalVA'])>=min(x['end_exclusive'],old['originalVA']+old['bytes'])
 assert len(covered)==12468 and len(fragments)==78 and covered=={v for g in graphs for i in g['instructions']for v in range(i['va'],i['va']+i['bytes'])}
 requested=[dict(originalVA=g['entry'],name=g['symbol'])for g in graphs]
 dp=ROOT.parent/'indirect-review/review.json';drp=ROOT.parent/'indirect-review/relationships.json';pin(dp,'16966e22b07f198f61c57e3f97c5c0e05250e54711a5eb7a02979bde31ca263c');pin(drp,'4bf87903d4d4e1be8307f47f65a50c5453e1c9d2bbdd926e3998d2df747238c1');d=json.loads(dp.read_text());dr=json.loads(drp.read_text())
 assert d['passed']and d['new_unique_code_bytes']==978 and d['new_instruction_count']==293 and len(d['new_physical_ranges'])==7 and not d['old_or_sealed_overlap']and not d['new_unresolved_indirect']
 pin(d['inspect_script']['path'],'58b6d74dc4bd243a3c52166fd7570d604c988b2d3af6fc6bccfc5d0143c1156d');assert d['inspect_script']['sha256']=='58b6d74dc4bd243a3c52166fd7570d604c988b2d3af6fc6bccfc5d0143c1156d'
 tables=[]
 for table in d['finite_tables']:
  va=table['base'];n=table['bytes'];assert table['all_raw_pre_JR_targets_even']and SHA(b[va-0x8000:va-0x8000+n])==table['sha256']
  assert all(row['ADD32_target_addend']==0 and row['target']==row['raw_pre_JR_address']==row['cleared_target']and(row['target']-va)&0xffffffff==row['raw_u32']for row in table['entries'])
  tables.append(dict(originalVA=va,bytes=n,sha256=table['sha256'],address_symbol='__tsl9v4160_address_'+format(va,'x'),entries=table['entries'],consumer_PC=table['site'],finite_index_domain=table['guard_fallthrough_u32_domain'],whole_original_object_extent_proved=False))
 assert len(tables)==4 and sum(x['bytes']for x in tables)==256 and sum(len(x['entries'])for x in tables)==64
 for x in d['new_physical_ranges']:
  region=set(range(x['originalVA'],x['end_exclusive']));assert not covered&region;covered|=region
  for old in base['allocations'].values():assert max(x['originalVA'],old['originalVA'])>=min(x['end_exclusive'],old['originalVA']+old['bytes'])
  fragments.append(dict(originalVA=x['originalVA'],end_exclusive=x['end_exclusive'],bytes=x['bytes'],sha256=x['sha256'],instruction_starts=x['instruction_starts'],owner_entries=[g['entry']for g in d['case_graphs']if any(x['originalVA']<=i['va']<x['end_exclusive']for i in g['instructions'])],role='finite_dispatch_case_delta_no_inferred_original_function_extent'))
 for g in d['case_graphs']:graphs.append(dict(g,graph_kind='finite_table_case_local_CFG_stop_on_known_storage',source_graph='independent_finite_dispatch_raw_bits_and_r2'))
 instruction_map={i['va']:i for g in graphs for i in g['instructions']};assert len(instruction_map)==len({i['va']for g in graphs for i in g['instructions']})
 assert covered=={v for i in instruction_map.values()for v in range(i['va'],i['va']+i['bytes'])}and len(covered)==13446 and len(fragments)==85
 fallthrough={}
 for edge in dr['known_code_edges']:
  if edge.get('kind')!='known_code_edge':continue
  pc=edge['sourcePC'];target=edge['target'];node=instruction_map[pc]
  if target==pc+node['bytes']and node['flow']!='direct_jump':fallthrough[pc,target]=dict(sourcePC=pc,target=target,source_bytes=node['bytes'],requires_original_VA_adjacency=True,arbitrary_fragment_layout_safe=False)
 known_sites={table['site']for table in d['finite_tables']};remaining=[x for x in r['indirect_transfer_inventory']if x['originalPC']not in known_sites];assert len(remaining)==6
 fragments.sort(key=lambda x:x['originalVA'])
 result=dict(t,schema='ID2966-post-table70-plus-finite-dispatch-native-CFG-v1',passed=True,evidence_pins=pins,root_count=70,entry_count=70,requested_entry_symbols=requested,graphs=graphs,instructions=[instruction_map[pc]for pc in sorted(instruction_map)],physical_fragments=fragments,total_captured_bytes=13446,requested_base_direct_roots=69,appended_followup_roots=[dict(identity='__tsl9v4160_address_1069e',originalVA=0x1069e,proof_path=str(fp),proof_sha256=SHA(fp.read_bytes()))],baseline_real_symbols=real,prior_UND_role_evidence=prior_roles,overlaps_with_baseline=[],sealed_triage_path=str(tp),sealed_triage_sha256=SHA(tp.read_bytes()),sealed_relationships_path=str(rp),sealed_relationships_sha256=SHA(rp.read_bytes()),root_local_hole_inventory=r['hole_inventory'],root_local_holes_not_zero_filled=True,indirect_transfer_sites=remaining,remaining_indirect_transfer_sites=remaining,finite_dispatch_proofs=[dict(path=str(dp),sha256=SHA(dp.read_bytes()),consumer_PC=table['site'],base=table['base'],bytes=table['bytes'],guard_PC=table['guard'],index_domain=table['guard_fallthrough_u32_domain'])for table in d['finite_tables']],finite_case_relationships=dict(path=str(drp),sha256=SHA(drp.read_bytes())),tables=tables,existing_code_views=[],fixed_layout_fallthrough_contracts=list(fallthrough.values()),FUNC_extent_is_entry_actual_fragment_only=True,original_C_ABI_unproved=True)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(entries=70,code_bytes=13446,RO=256,physical_code_fragments=85,old_overlap=0,opaque_entry_views=1,table_words=64,unknown_indirect_sites=len(result['indirect_transfer_sites']),fixed_layout_fallthrough_edges=len(fallthrough))))

if __name__=='__main__':main()
