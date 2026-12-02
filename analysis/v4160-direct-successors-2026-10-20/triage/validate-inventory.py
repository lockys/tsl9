"""Independent host recheck of successor66 actual roots and physical inventory."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 t=json.loads((ROOT/'triage.json').read_text());r=json.loads((ROOT/'relationships.json').read_text());b=Path(t['source']['path']).read_bytes()
 assert SHA(b)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert SHA((ROOT/'triage.json').read_bytes())==r['triage_sha256']
 receipt=Path(t['baseline_receipt']);base=json.loads(receipt.read_text());assert SHA(receipt.read_bytes())==t['baseline_receipt_sha256']=='86ca0554708a6f058d7d86caaf0c1c5c7828a93fcd3676c3264c0a74949ab84d'
 specpath=Path(t['frontier_spec_path']);assert SHA(specpath.read_bytes())==t['frontier_spec_sha256']==base['source_files']['evidence\\post-table-code-integration.json']
 spec=json.loads(specpath.read_text());obj=Path(t['baseline_actual_object']);assert SHA(obj.read_bytes())==base['modes']['c']['integrated_sha256']==t['baseline_actual_object_sha256']=='4ce1796cef520fb8c94b62e078ae3538a58745200cde038037a35f679a8051b4'
 parser=load(W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py','sealed_ELF');elf=parser.ELF(obj)
 raw=load(W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py','sealed_raw');raw.P=Path(t['source']['path']);raw.B=b
 selector=load(ROOT/'triage-next.py','inventory_selector');actual={};omitted=[]
 for relocation in elf.relocs:
  if relocation['type']not in[16,17,44,45]or relocation['symbol']['index']!=0:continue
  name=relocation['symbol']['name'];target=spec['expected_undefined_symbols'][name]+relocation['addend'];pc=base['allocations'][relocation['section']]['originalVA']+relocation['offset']
  assert selector.encoded_control(b,pc,relocation['type'])==target
  if name=='__tsl9v4160_rom_entry':assert target==0x40000;omitted.append(pc);continue
  assert name not in actual or actual[name]['target']==target
  actual.setdefault(name,dict(target=target,PCs=[]))['PCs'].append(pc)
 assert len(actual)==t['root_count']==r['root_count']==66 and len(base['allocations'])==315
 assert set(actual)=={g['symbol']for g in t['graphs']}and len({g['entry']for g in t['graphs']})==66
 union=set();instructions={};unknown_indirect=set();sum_root_bytes=0
 for graph in t['graphs']:
  entry=graph['entry'];assert actual[graph['symbol']]['target']==entry
  assert sorted(actual[graph['symbol']]['PCs'])==sorted(x['originalPC']for x in graph['incoming_actual_ELF_relocations'])
  assert all(row['original_bits_target_verified']for row in graph['incoming_actual_ELF_relocations'])
  assert graph['safe_bounded_capture_candidate']and not any(graph[key]for key in['limits','unsupported_sites','instruction_overlap_sites','r2_mismatch_sites','unclosed_linear_boundary','existing_allocation_overlaps','linear_domain_extensions'])
  nodes={i['va']:i for i in graph['instructions']};outside=set();covered=set();calls=[]
  for pc,node in nodes.items():
   width,flow,edges,call=raw.flow(pc);assert node['bytes']==width and node['flow']==flow and node['successors']==edges
   assert node['raw_hex']==b[pc-0x8000:pc-0x8000+width].hex()and node.get('disassembly')
   if call:calls.append(dict(site=pc,**call))
   for target in edges:
    edgekind='fallthrough'if target==pc+width and flow!='direct_jump'else'explicit_control'
    if entry<=target<entry+4096 and not target&1:assert target in nodes
    else:outside.add((target,edgekind))
   covered.update(range(pc,pc+width))
   if pc in instructions:assert instructions[pc]['raw_hex']==node['raw_hex']
   instructions[pc]=node
   if flow in['indirect_call','indirect_tail']:unknown_indirect.add(pc)
  assert sorted(calls,key=lambda x:x['site'])==sorted(graph['calls'],key=lambda x:x['site'])
  assert outside=={(v['target'],v['edge_kind'])for v in graph['outside_local_domain_edges']}
  assert not any(kind=='fallthrough'for _,kind in outside)
  assert len(covered)==graph['reachable_bytes']and len(covered)==sum(i['bytes']for i in nodes.values())
  union|=covered;sum_root_bytes+=len(covered)
  assert sum(run['bytes']for run in graph['reachable_ranges'])==len(covered)
  for run in graph['reachable_ranges']:assert SHA(b[run['start']-0x8000:run['end_exclusive']-0x8000])==run['sha256']
  for old in base['allocations'].values():assert not any(old['originalVA']<=pc<old['originalVA']+old['bytes']for pc in covered)
 assert len(union)==r['total_unique_reachable_bytes']==r['proposed_unique_new_bytes']==5800 and sum_root_bytes-len(union)==38
 proposed=set()
 for fragment in r['proposed_physical_fragments']:
  region=set(range(fragment['start'],fragment['end_exclusive']));assert not proposed&region;proposed|=region
  assert SHA(b[fragment['start']-0x8000:fragment['end_exclusive']-0x8000])==fragment['sha256']
 assert proposed==union and len(r['proposed_physical_fragments'])==67
 assert len(t['pairwise_reachable_overlaps'])==1 and t['pairwise_reachable_overlaps']==r['root_shared_pairs']
 shared=t['pairwise_reachable_overlaps'][0];assert shared['a']==0xd53c and shared['b']==0xe220 and shared['shared_bytes']==38 and not shared['instruction_boundary_conflict']
 assert not r['nonzero_direct_control_references']and not any(row['resolution']['kind']=='inside_existing_physical_capture_without_exported_covering_symbol'for row in r['source_reference_sites'])
 assert len(unknown_indirect)==8 and len(r['indirect_transfer_inventory'])==9
 assert sum(bool(g['hole_bytes'])for g in t['graphs'])==2 and len(r['hole_inventory'])==2
 assert len(r['AUIPC_inventory'])==143 and not any('status'in row for row in r['AUIPC_inventory'])
 assert len(r['all_nonzero_provider_offset_references'])==107 and all(row['resolution']['provider']['name']=='__tsl9v4160_ram'for row in r['all_nonzero_provider_offset_references'])
 assert not r['prior_materialized_identity_new_direct_uses']
 unique_holes={va for g in t['graphs']for va in range(g['entry'],g['span']['end_exclusive'])if va not in{at for i in g['instructions']for at in range(i['va'],i['va']+i['bytes'])}}
 global_unknown_holes={va for va in unique_holes if va not in union and not any(old['originalVA']<=va<old['originalVA']+old['bytes']for old in base['allocations'].values())}
 result=dict(schema='ID2966-direct-successor66-inventory-host-validation-v1',passed=True,source_sha256=SHA(b),baseline_receipt_sha256=SHA(receipt.read_bytes()),baseline_object_sha256=SHA(obj.read_bytes()),source_files={name:SHA((ROOT/name).read_bytes())for name in['triage-next.py','analyze-relationships.py','triage.json','relationships.json','validate-inventory.py']},actual_direct_root_count=66,actual_incoming_direct_relocation_count=sum(len(v['PCs'])for v in actual.values()),ROM_direct_relocation_count=len(omitted),original_encoded_incoming_targets_verified=True,actual_UND_count=116,remaining_non_direct_UND_count=49,old_allocation_count=315,reachable_code_bytes=len(union),reachable_instruction_count=len(instructions),sum_per_root_reachable_bytes=sum_root_bytes,proposed_physical_fragments=67,holes_roots=2,sum_root_local_hole_bytes=sum(g['hole_bytes']for g in t['graphs']),unique_root_local_hole_positions=len(unique_holes),globally_uncovered_hole_positions=len(global_unknown_holes),unsupported_or_limit_failures=0,old_overlap_bytes=0,shared_bytes_across_roots=38,shared_boundary_conflicts=0,linear_extensions=0,direct_control_nonzero_addend_sites=0,old_cold_section_view_needs=0,normal_PCREL_pairs=143,RAM_carrier_nonzero_offset_sites=107,unknown_indirect_unique_sites=8,unknown_indirect_per_root_records=9,prior_opaque_new_direct_uses=0,native_provider_generated=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 (ROOT/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:result[k]for k in['passed','actual_direct_root_count','reachable_code_bytes','reachable_instruction_count','proposed_physical_fragments','holes_roots','unknown_indirect_unique_sites','globally_uncovered_hole_positions']}))
if __name__=='__main__':main()
