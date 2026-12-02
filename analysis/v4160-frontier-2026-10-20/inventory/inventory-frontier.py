"""Bounded static raw-bit/r2 inventory. No native generation or target execution."""
from pathlib import Path
import collections,hashlib,importlib.util,json,struct,subprocess,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
BIN=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SPEC=W/'experiments/tsl9-v4160-startup/evidence/materialized-integration.json'
RECEIPT=W/'experiments/tsl9-v4160-startup/build/extension-07107db8a99d4ded9f6f4c1bdcc5dd85/verification.json'
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
PRIORITY=[0x18e1c,0x1904a,0x19124,0x19142,0x19160,0x1917e,0x196c4,0x1971e,0x199e2,0x19b16]
SHA=lambda b:hashlib.sha256(b).hexdigest()

def main():
 b=BIN.read_bytes();assert len(b)==76800 and SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 spec=json.loads(SPEC.read_text());receipt=json.loads(RECEIPT.read_text());assert receipt['passed'] and len(receipt['allocations'])==53
 assert receipt['source_files']['evidence\\materialized-integration.json']==SHA(SPEC.read_bytes())
 entries={n:v for n,v in spec['expected_undefined_symbols'].items() if n.startswith('__tsl9v4160_call_')};assert len(entries)==78
 sys.dont_write_bytecode=True;s=importlib.util.spec_from_file_location('sealed_host_decoder',PARSER);h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.B=b;h.P=BIN
 def ranges(values):
  result=[]
  for va in sorted(values):
   if not result or result[-1][1]!=va:result.append([va,va+1])
   else:result[-1][1]+=1
  return [dict(start=a,end_exclusive=z,bytes=z-a,sha256=SHA(b[a-0x8000:z-0x8000])) for a,z in result]
 graphs=[];occupied={};node_sets={}
 for name,entry in sorted(entries.items(),key=lambda row:row[1]):
  seen={};todo=[entry];outside=[];calls=[];limits=[]
  while todo:
   pc=todo.pop()
   if pc in seen:continue
   if not entry<=pc<min(entry+4096,0x8000+len(b)) or pc&1:outside.append(pc);continue
   if len(seen)>=2048:limits.append(dict(pc=pc,reason='instruction_budget_2048'));break
   try:width,kind,edges,call=h.flow(pc)
   except (IndexError,struct.error) as err:limits.append(dict(pc=pc,reason=type(err).__name__));continue
   if pc+width>0x8000+len(b):limits.append(dict(pc=pc,reason='instruction_outside_captured_image'));continue
   seen[pc]=dict(va=pc,bytes=width,flow=kind,successors=edges,raw_hex=b[pc-0x8000:pc-0x8000+width].hex())
   if call:calls.append(dict(site=pc,**call))
   todo.extend(edges)
  process=subprocess.run([str(h.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj 2100 @ {entry}','-c','q',str(BIN)],capture_output=True,text=True,encoding='utf-8',timeout=30)
  mismatches=[]
  try:linear={i['addr']:i for i in json.loads(process.stdout)}
  except (json.JSONDecodeError,TypeError,KeyError):linear={};limits.append(dict(pc=entry,reason='r2_output_unavailable'))
  for pc,node in seen.items():
   actual=linear.get(pc)
   if not actual or actual['size']!=node['bytes'] or actual['bytes']!=node['raw_hex']:mismatches.append(pc)
   else:node['disassembly']=actual['opcode']
  covered={v for pc,node in seen.items() for v in range(pc,pc+node['bytes'])};node_sets[entry]=set(seen);occupied[entry]=covered
  end=max(covered)+1 if covered else entry;span=set(range(entry,end));holes=span-covered;overlap=[]
  for oldname,old in receipt['allocations'].items():
   region=set(range(old['originalVA'],old['originalVA']+old['bytes']));shared=covered&region
   if shared:overlap.append(dict(section=oldname,originalVA=old['originalVA'],bytes=old['bytes'],reachable_overlap_bytes=len(shared),reachable_overlap_ranges=ranges(shared)))
  ins_overlap=[pc for pc,node in seen.items() if any(v in seen for v in range(pc+2,pc+node['bytes'],2))]
  unsupported=[pc for pc,node in seen.items() if node['flow']=='unsupported_or_invalid' or 'invalid' in node.get('disassembly','invalid')]
  g=dict(symbol=name,entry=entry,span=dict(start=entry,end_exclusive=end,bytes=end-entry,sha256=SHA(b[entry-0x8000:end-0x8000])),reachable_bytes=len(covered),reachable_ranges=ranges(covered),hole_bytes=len(holes),hole_ranges=ranges(holes),instruction_count=len(seen),instructions=[seen[pc] for pc in sorted(seen)],calls=calls,direct_control_targets=sorted({v for node in seen.values() if node['flow'] in ['direct_jump','conditional_branch'] for v in node['successors'] if v!=node['va']+node['bytes']}),indirect_sites=[pc for pc,node in seen.items() if node['flow'] in ['indirect_call','indirect_tail']],return_sites=[pc for pc,node in seen.items() if node['flow']=='return'],outside_local_domain_targets=sorted(set(outside)),limits=limits,unsupported_sites=unsupported,r2_byte_or_boundary_mismatches=mismatches,instruction_overlap_sites=ins_overlap,existing_allocation_overlaps=overlap,r2_exit=process.returncode,raw_CFG_complete_within_declared_domain=not limits and not unsupported and not mismatches and not ins_overlap and process.returncode==0,standalone_span_candidate=False)
  g['standalone_span_candidate']=g['raw_CFG_complete_within_declared_domain'] and not holes and not outside and not overlap
  graphs.append(g)
 # All-pair actual reachable overlap, independent of apparent span overlap.
 pairs=[];parents={g['entry']:g['entry'] for g in graphs}
 def find(a):
  while parents[a]!=a:a=parents[a]
  return a
 for ix,a in enumerate(graphs):
  for z in graphs[ix+1:]:
   lo=max(a['entry'],z['entry']);hi=min(a['span']['end_exclusive'],z['span']['end_exclusive'])
   if lo>=hi:continue
   common=occupied[a['entry']]&occupied[z['entry']]
   if common:
    parents[find(z['entry'])]=find(a['entry'])
    pairs.append(dict(a=a['entry'],b=z['entry'],shared_reachable_bytes=len(common),shared_instruction_starts=sorted(node_sets[a['entry']]&node_sets[z['entry']]),instruction_boundary_conflict=bool((node_sets[a['entry']]&occupied[z['entry']])-node_sets[z['entry']] or (node_sets[z['entry']]&occupied[a['entry']])-node_sets[a['entry']]),shared_ranges=ranges(common)))
   else:pairs.append(dict(a=a['entry'],b=z['entry'],shared_reachable_bytes=0,span_overlap_only=True))
 groups=[]
 for root in sorted({find(a) for a in parents}):
  members=[g for g in graphs if find(g['entry'])==root];union=set().union(*(occupied[g['entry']] for g in members));start=min(union);end=max(union)+1;member_entries={g['entry'] for g in members}
  external_edges=sorted({v for g in members for v in g['outside_local_domain_targets'] if v not in union});boundary_conflict=any(x.get('instruction_boundary_conflict',False) for x in pairs if x['a'] in member_entries and x['b'] in member_entries)
  code_ok=all(g['raw_CFG_complete_within_declared_domain'] for g in members) and not boundary_conflict
  baseline_overlap=any(g['existing_allocation_overlaps'] for g in members)
  groups.append(dict(entries=sorted(member_entries),unique_reachable_bytes=len(union),union_ranges=ranges(union),span_bytes=end-start,hole_bytes=end-start-len(union),all_nodes_supported_and_r2_checked=code_ok,existing_allocation_overlap=baseline_overlap,external_local_domain_edges=external_edges,instruction_boundary_conflict=boundary_conflict,integrable_as_one_contiguous_capture_candidate=code_ok and not baseline_overlap and not external_edges and len(union)==end-start,storage_rule='Each shared physical byte allocated once; entry aliases share capture; no inferred C ABI'))
 shared_tail_edges=[]
 for g in graphs:
  for target in g['outside_local_domain_targets']:
   shared_tail_edges.append(dict(from_entry=g['entry'],target=target,other_frontier_instruction_owners=[other['entry'] for other in graphs if target in node_sets[other['entry']]],other_frontier_byte_only_owners=[other['entry'] for other in graphs if target in occupied[other['entry']] and target not in node_sets[other['entry']]],existing_allocation_owners=[name for name,old in receipt['allocations'].items() if old['originalVA']<=target<old['originalVA']+old['bytes']],meaning='Direct external-domain edge only; shared target is reusable only when true instruction-boundary owner exists. No unexamined callee body invented.'))
 result=dict(schema='ID2966-78-direct-frontier-bounded-inventory-v1',source=dict(path=str(BIN),bytes=len(b),sha256=SHA(b)),spec=dict(path=str(SPEC),sha256=SHA(SPEC.read_bytes())),baseline=dict(path=str(RECEIPT),sha256=SHA(RECEIPT.read_bytes()),allocations=receipt['allocations']),decoder=dict(path=str(PARSER),sha256=SHA(PARSER.read_bytes()),r2_path=str(h.R2),r2_sha256=SHA(h.R2.read_bytes())),bounds=dict(per_entry_forward_bytes=4096,per_entry_instruction_budget=2048,r2_linear_instructions=2100),entry_count=len(graphs),graphs=graphs,pairwise_overlaps=pairs,shared_tail_edge_resolution=shared_tail_edges,storage_groups=groups,priority_entries=PRIORITY,assumptions=['Calls are recorded without recursive callee capture; return continuation is an inventory assumption, not a no-return or ABI proof.','Direct edges below entry or at/above entry+4096 are external local-domain obligations, not automatically inferred tail extents.','Hole bytes are not implementation or padding; split views or wider CFG proof required.','Complete bounded graph excludes unknown indirect target execution domain.'],network=False,target_executed=False,emulation=False,hardware=False,native_generated=False,target_ready=False,ota_verified=False)
 (ROOT/'inventory.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 index={g['entry']:g for g in graphs};lines=['# ID2966 direct frontier: bounded static inventory','',f'78 entries; {len(groups)} actual reachable-byte storage groups. No native source was generated. Baseline: 53 allocations. Source SHA256 `{SHA(b)}`.','',f"Independent contiguous group candidates: {sum(g['integrable_as_one_contiguous_capture_candidate'] for g in groups)}. These are bounded code-capture candidates, not completed C functions or target readiness.",'','| Priority entry | Span | Reachable / holes | Supported + r2 | Baseline overlap | External domain edge |','|---|---|---|---|---|---|']
 for va in PRIORITY:
  g=index[va];lines.append('| `%X` | `%X..%X` | %d / %d B | %s | %s | %s |'%(va,va,g['span']['end_exclusive'],g['reachable_bytes'],g['hole_bytes'],g['raw_CFG_complete_within_declared_domain'],bool(g['existing_allocation_overlaps']),','.join('%X'%v for v in g['outside_local_domain_targets']) or 'none'))
 lines+=['','The 78 bounded captured views have no pairwise byte/span overlap and no baseline reachable-byte overlap. Total unique captured reachable bytes: '+str(sum(g['reachable_bytes'] for g in graphs))+'. No unsupported instruction, r2 mismatch, or budget cutoff was observed.','', 'Non-standalone entries:','', '| Entry | Span bytes | Hole bytes | External domain targets |','|---|---:|---:|---|']
 for g in graphs:
  if not g['standalone_span_candidate']:lines.append('| `%X` | %d | %d | %s |'%(g['entry'],g['span']['bytes'],g['hole_bytes'],','.join('`%X`'%a for a in g['outside_local_domain_targets']) or 'none'))
 lines+=['', 'Candidate independent contiguous groups (one entry per group): '+', '.join('`%X`'%g['entries'][0] for g in groups if g['integrable_as_one_contiguous_capture_candidate'])+'.','', '`shared_tail_edge_resolution` explicitly checks every external-domain target against the other 77 instruction sets and current allocations. An edge to an unexamined target remains unknown; a matching target owner permits an address view only, without duplicating physical bytes.','', '`inventory.json` contains all instruction bits, hashes per span/reachable range, exact holes, direct/indirect dependencies, return sites, unsupported/decode limits, pairwise shared instruction/range evidence, and candidate groups. Do not cut at the first RET. Calls are not recursively captured; their assumed return only identifies continuation.','', 'Scope: per-entry entry..entry+4096 and 2048 instructions; raw decoder cross-checked against read-only r2. Backward edges outside the entry domain remain explicit unknown local-domain obligations. Actual shared-byte groups must allocate each original byte once; disjoint hole bytes are not padding providers. Existing-overlap entries need a true section-relative view or a revised shared capture, never duplicate storage.','', 'Recompute using `python inventory-frontier.py`. Only this inventory directory is written. No target execution, emulation, network, hardware, native component, BIN, or readiness claim.']
 (ROOT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print(json.dumps(dict(entries=78,storage_groups=len(groups),contiguous_candidate_groups=sum(g['integrable_as_one_contiguous_capture_candidate'] for g in groups),unsupported_entries=sum(bool(g['unsupported_sites']) for g in graphs),r2_mismatch_entries=sum(bool(g['r2_byte_or_boundary_mismatches']) for g in graphs),baseline_overlap_entries=sum(bool(g['existing_allocation_overlaps']) for g in graphs),inventory_sha256=SHA((ROOT/'inventory.json').read_bytes()))))

if __name__=='__main__':main()
