"""Proposed byte partitions and actual provider/offset reference evidence only."""
from pathlib import Path
import collections,hashlib,json,struct
ROOT=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x
def main():
 p=ROOT/'triage.json';e=json.loads(p.read_text());b=Path(e['source']['path']).read_bytes();assert SHA(b)==e['source']['sha256'];assert e['root_count']==84
 assert e['omitted_ROM_direct_edges']and all(r['target_base']==0x40000 for r in e['omitted_ROM_direct_edges'])
 assert SHA(Path(e['baseline_receipt']).read_bytes())==e['baseline_receipt_sha256']=='6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25'
 refs=[];auipc=[];classification=[];allbytes=set();newbytes=set();newnodes={};owners={};shared_conflicts={v for pair in e['pairwise_reachable_overlaps']if pair['instruction_boundary_conflict']for v in[pair['a'],pair['b']]}
 def provider(va):
  exact=[s for s in e['baseline_real_symbols']if s['originalVA']==va]
  if exact:return dict(kind='existing_exact_section_relative_symbol',candidates=exact,nonzero_addend_required=False)
  containing=[s for s in e['baseline_real_symbols']if s['size']and s['originalVA']<va<s['originalVA']+s['size']]
  if containing:
   selected=sorted(containing,key=lambda s:(s['elf_type']not in[1,2],s['size'],s['name']))[0]
   return dict(kind='existing_actual_provider_plus_offset',provider=selected,addend=va-selected['originalVA'],nonzero_addend_required=True,arbitrary_address_is_not_provider=True)
  sections=[dict(name=n,**s)for n,s in e['existing_allocations'].items()if s['originalVA']<=va<s['originalVA']+s['bytes']]
  if sections:return dict(kind='inside_existing_physical_capture_without_exported_covering_symbol',allocations=sections,alias_or_binding_proof_still_needed=True)
  owning=[g['entry']for g in e['graphs']if any(i['va']==va for i in g['instructions'])]
  if owning:return dict(kind='candidate_local_instruction_address_not_yet_provider',candidate_entries=owning,no_native_provider_generated=True)
  return dict(kind='unprovided_numeric_target_no_body_or_type_inferred')
 for g in e['graphs']:
  root=g['entry'];shared=[pair for pair in e['pairwise_reachable_overlaps']if root in[pair['a'],pair['b']]]
  if not g['safe_bounded_capture_candidate']or root in shared_conflicts:status='needs_more_decode_or_boundary_proof_KEEP_ROOT_UND'
  elif g['existing_allocation_overlaps']or g['hole_bytes']or shared:status='bounded_nodes_proved_requires_split_or_shared_storage_plan'
  else:status='bounded_contiguous_new_bytes_capture_candidate'
  classification.append(dict(symbol=g['symbol'],entry=root,status=status,span=g['span'],reachable_bytes=g['reachable_bytes'],hole_bytes=g['hole_bytes'],existing_overlaps=g['existing_allocation_overlaps'],root_shared_pairs=shared,linear_domain_extensions=g['linear_domain_extensions'],limits=g['limits'],external_control_edges=g['outside_local_domain_edges'],indirect_transfer_sites=g['indirect_transfer_sites'],full_original_function_extent_proved=False))
  for i in g['instructions']:
   pc=i['va'];raw=bytes.fromhex(i['raw_hex']);assert raw==b[pc-0x8000:pc-0x8000+i['bytes']];allbytes.update(range(pc,pc+i['bytes']))
   prior=[s for s in e['existing_allocations'].values()if max(pc,s['originalVA'])<min(pc+i['bytes'],s['originalVA']+s['bytes'])]
   if not prior and g['safe_bounded_capture_candidate']and root not in shared_conflicts:
    if pc in newnodes:assert newnodes[pc]['raw_hex']==i['raw_hex']
    newnodes[pc]=i;owners.setdefault(pc,[]).append(root);newbytes.update(range(pc,pc+i['bytes']))
   targets=[]
   if i['flow']=='direct_call':targets=[c['target']for c in g['calls']if c['site']==pc and'target'in c]
   elif i['flow']=='direct_jump':targets=i['successors']
   elif i['flow']=='conditional_branch':targets=i['successors'][:1]
   for target in targets:refs.append(dict(root=root,originalPC=pc,role='direct_control',flow=i['flow'],target=target,raw_hex=i['raw_hex'],resolution=provider(target)))
   value=int.from_bytes(raw,'little')
   if i['bytes']==4 and value&127==0x17:
    low=struct.unpack_from('<I',b,pc+4-0x8000)[0]
    if low&127 in[3,0x13,0x23]and(low>>15)&31==(value>>7)&31:
     imm=(((low>>25)<<5)|((low>>7)&31))if low&127==0x23 else low>>20;target=(pc+SX(value&0xfffff000,32)+SX(imm,12))&0xffffffff
     row=dict(root=root,originalPC=pc,lowPC=pc+4,role='PCREL_address_or_memory_operand',low_type='S'if low&127==0x23 else'I',target=target,high_raw_hex=i['raw_hex'],low_raw_hex=b[pc+4-0x8000:pc+8-0x8000].hex(),resolution=provider(target));refs.append(row);auipc.append(row)
    else:auipc.append(dict(root=root,originalPC=pc,high_raw_hex=i['raw_hex'],status='AUIPC_nonstandard_LOW_or_self_PC_needs_separate_static_proof',next_raw_hex=b[pc+4-0x8000:pc+16-0x8000].hex()))
 # Merely a proposed physical byte inventory: no code, aliases, objects or ELF.
 proposed=[];entry_points={g['entry']for g in e['graphs']}
 for pc,i in sorted(newnodes.items()):
  if not proposed or proposed[-1]['end_exclusive']!=pc or pc in entry_points:proposed.append(dict(start=pc,end_exclusive=pc+i['bytes'],instruction_starts=[pc]))
  else:proposed[-1]['end_exclusive']=pc+i['bytes'];proposed[-1]['instruction_starts'].append(pc)
 for fragment in proposed:fragment.update(bytes=fragment['end_exclusive']-fragment['start'],sha256=SHA(b[fragment['start']-0x8000:fragment['end_exclusive']-0x8000]),owner_entries=sorted({v for pc in fragment['instruction_starts']for v in owners[pc]}),no_provider_generated=True)
 offsets=[r for r in refs if r['resolution'].get('nonzero_addend_required')];control_offsets=[r for r in offsets if r['role']=='direct_control'];status_counts=dict(collections.Counter(r['status']for r in classification))
 indirect=[]
 for g in e['graphs']:
  for site in g['indirect_transfer_sites']:
   context=[i for i in g['instructions']if site['originalPC']-32<=i['va']<=site['originalPC']]
   indirect.append(dict(root=g['entry'],**site,ordered_address_context=context,context_is_not_dominance_or_pointer_provenance_proof=True,nearby_materialized_operands=[r for r in auipc if r['root']==g['entry']and site['originalPC']-48<=r['originalPC']<site['originalPC']]))
 hole_inventory=[]
 def byte_runs(points):
  out=[]
  for va in sorted(points):
   if not out or out[-1]['end_exclusive']!=va:out.append(dict(start=va,end_exclusive=va+1))
   else:out[-1]['end_exclusive']=va+1
  for item in out:item['bytes']=item['end_exclusive']-item['start']
  return out
 for g in e['graphs']:
  runs=g['reachable_ranges'];holes=[dict(start=a['end_exclusive'],end_exclusive=z['start'],bytes=z['start']-a['end_exclusive'])for a,z in zip(runs,runs[1:])if a['end_exclusive']<z['start']]
  if holes:
   for hole in holes:
    region=set(range(hole['start'],hole['end_exclusive']));old={va for va in region if any(o['originalVA']<=va<o['originalVA']+o['bytes']for o in e['existing_allocations'].values())};other=region&allbytes
    hole.update(other_candidate_root_coverage=byte_runs(other),old_storage_coverage=byte_runs(old),uncovered_by_all_old_and_candidate_storage=byte_runs(region-old-other),other_candidate_owner_entries=[z['entry']for z in e['graphs']if any(i['va']in region for i in z['instructions'])])
   hole_inventory.append(dict(root=g['entry'],holes=holes,total_hole_bytes=sum(h['bytes']for h in holes),not_reached_by_this_root=True,semantic_role_not_inferred_from_gap=True,zero_fill_or_implicit_storage_forbidden=True))
 unknown={}
 for row in refs:
  if row['resolution']['kind']!='unprovided_numeric_target_no_body_or_type_inferred':continue
  item=unknown.setdefault(row['target'],dict(originalVA=row['target'],reference_roles=[],source_sites=[],prior_identities=[n for n,va in e['prior_undefined_symbol_identity'].items()if va==row['target']]))
  if row['role']not in item['reference_roles']:item['reference_roles'].append(row['role'])
  if row['originalPC']not in item['source_sites']:item['source_sites'].append(row['originalPC'])
 dual_use=[dict(identity=n,originalVA=va,new_direct_source_sites=sorted({r['originalPC']for r in refs if r['role']=='direct_control'and r['target']==va}),original_identity_type_not_changed=True)for n,va in e['prior_undefined_symbol_identity'].items()if n in e['non_direct_UND_identities']and any(r['role']=='direct_control'and r['target']==va for r in refs)]
 result=dict(schema='ID2966-frontier84-candidate-storage-and-reference-relations-v1',passed=True,triage_sha256=SHA(p.read_bytes()),source=e['source'],baseline_receipt_sha256=e['baseline_receipt_sha256'],root_count=e['root_count'],classifications=classification,classification_counts=status_counts,total_unique_reachable_bytes=len(allbytes),proposed_unique_new_bytes=len(newbytes),proposed_physical_fragments=proposed,source_reference_sites=refs,AUIPC_inventory=auipc,all_nonzero_provider_offset_references=offsets,nonzero_direct_control_references=control_offsets,raw_direct_coverage_verifier_must_add_semantic_addend=bool(control_offsets),root_shared_pairs=e['pairwise_reachable_overlaps'],hole_inventory=hole_inventory,indirect_transfer_inventory=indirect,unprovided_reference_targets=sorted(unknown.values(),key=lambda r:r['originalVA']),prior_materialized_identity_new_direct_uses=dual_use,source_ABI_or_full_original_function_extent_proved=False,native_provider_generated=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 (ROOT/'relationships.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 lines=['# ID2966 direct frontier84: read-only candidate inventory','',f'{e["root_count"]} actual direct-UND identities (resident ROM excluded), chosen from actual RELA16/17/44/45. No native provider, alias or BIN was generated. Baseline receipt SHA `{e["baseline_receipt_sha256"]}`;{e["actual_allocation_count"]} existing allocations.','',f'Unique reachable bytes: {len(allbytes)}; proposed unique new bytes: {len(newbytes)}; proposed physical fragments: {len(proposed)}. Classification: `{json.dumps(status_counts,sort_keys=True)}`. These are bounded instruction captures, not proved complete C functions.','', '| Root | Span | Reachable / holes | Candidate class | Old/shared overlap | Outgoing explicit targets |','|---|---|---|---|---|---|']
 for row in classification:lines.append('| `%X` | `%X..%X` | %d / %d B | %s | %d / %d | %s |'%(row['entry'],row['span']['start'],row['span']['end_exclusive'],row['reachable_bytes'],row['hole_bytes'],row['status'],len(row['existing_overlaps']),len(row['root_shared_pairs']),','.join('`%X`'%v['target']for v in row['external_control_edges'])or'none'))
 lines+=['',f'Existing real-provider+offset references: {len(offsets)}; direct-control nonzero-offset sites: {len(control_offsets)}. The complete per-site originalPC/target/provider/addend ledger is in relationships.json. Existing RAM carrier+offset is address evidence only, never runtime content.','', '| Control site | Original target | Actual provider | Addend |','|---|---|---|---:|']
 for r in control_offsets:lines.append('| `%X` | `%X` | `%s` | %d |'%(r['originalPC'],r['target'],r['resolution']['provider']['name'],r['resolution']['addend']))
 lines+=['',f'Normal adjacent-I/S AUIPC pairs: {sum("target"in r for r in auipc)}; nonstandard AUIPC requiring separate proof: {sum("status"in r for r in auipc)}. All high/low fields and exact target classifications are retained; opaque addresses are not promoted to code by appearance.','', 'Bounds: actual next requested-entry/old-storage start is the local no-link-tail frontier; conditional and linear/call-return successors are followed across it within the captured image. Every outward no-link edge is independently tied to true existing/new storage or separately investigated necessary followup. No arbitrary4K distance cutoff is used. Hard40000-instruction/image-end/unsupported/r2/instruction-overlap failures fail candidacy and keep the root UND. Every observed extension, cutoff, unsupported site, hole and raw instruction is in triage.json. R2 disassembles each reachable run, avoiding assumptions about unvisited gaps.','', 'Calls are not recursively captured; their continuation is an inventory assumption. Unknown indirect transfer domains, ABI and original complete function extents remain open. Shared tails require one physical storage allocation; an existing section body must be referenced by a true symbol+offset or a separately justified binding, never duplicated or implemented as an ABS address. A root-local hole can contain another candidate root or old storage; hole_inventory explicitly separates those bytes from globally uncovered bytes. No hole is filled implicitly.','', 'Recompute offline: `python triage-next.py`, then `python analyze-relationships.py`, then `python validate-inventory.py`. Only this new folder is written. No old sealed scope, experiment, D or publication checkout was changed. No target execution/emulation, network or hardware.']
 (ROOT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print(json.dumps(dict(roots=e['root_count'],classification=status_counts,reachable_bytes=len(allbytes),new_bytes=len(newbytes),fragments=len(proposed),control_offsets=len(control_offsets),all_offset_sites=len(offsets),normal_AUIPC_pairs=sum('target'in r for r in auipc),special_AUIPC=sum('status'in r for r in auipc))))
if __name__=='__main__':main()
