"""Two actual materialized callback entries, raw/r2 CFG stop on known storage."""
from pathlib import Path
import hashlib,importlib.util,json,struct,subprocess,sys
from collections import Counter
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
BASE=W/'experiments/tsl9-v4160-startup/build/table-extension-fbae5cf1888447b5b1efbf9f1554c67c/verification.json';SPEC=W/'experiments/tsl9-v4160-startup/evidence/residual-code-integration.json';BIN=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';DECODER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 assert SHA(BASE.read_bytes())=='683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee';base=json.loads(BASE.read_text());spec=json.loads(SPEC.read_text());assert base['passed']and SHA(SPEC.read_bytes())==base['source_files']['evidence\\residual-code-integration.json'];b=BIN.read_bytes();assert len(b)==76800 and SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';h=load(DECODER,'raw');h.P=BIN;h.B=b;host=load(PARSER,'elf');obj=Path(base['modes']['c']['integrated_object']);assert SHA(obj.read_bytes())==base['modes']['c']['integrated_sha256']=='27102f00c7398039e34d0aacf9af6843ddcb444861ae5de27163c5dbfd6353a7';elf=host.ELF(obj);assert len(elf.relocs)==6258 and len(base['allocations'])==547 and len(spec['expected_undefined_symbols'])==63
 targets={0xf4d0:'__tsl9v4160_address_f4d0',0xf578:'__tsl9v4160_address_f578'};normalplan=dict(sections=[dict(row,name=n)for n,row in base['allocations'].items()],expected_undefined_symbols={n:dict(originalVA=v)for n,v in spec['expected_undefined_symbols'].items()});allrefs=[];incoming={va:[]for va in targets}
 for row in elf.relocs:
  target=host.normalized(elf,row,normalplan);pc=base['allocations'][row['section']]['originalVA']+row['offset'];item=dict(sourcePC=pc,source_section=row['section'],offset=row['offset'],type=row['type'],symbol=row['symbol']['name'],symbol_type=row['symbol']['type'],symbol_shndx=row['symbol']['index'],addend=row['addend'],normalized_target=target);allrefs.append(item)
  if target in incoming:incoming[target].append(item)
 assert [len(incoming[va])for va in targets]==[2,2]and all(x['type']==23 and x['symbol']==targets[va]and x['symbol_type']==0 and x['symbol_shndx']==0 for va in targets for x in incoming[va])
 for va,rows in incoming.items():
  for row in rows:
   pc=row['sourcePC'];hi,lo=struct.unpack_from('<II',b,pc-0x8000);assert hi&127==0x17 and lo&127==0x13 and(hi>>7)&31==(lo>>15)&31==(lo>>7)&31==15;assert(pc+host.SX(hi&0xfffff000,32)+host.SX(lo>>20,12))&0xffffffff==va;row.update(high_raw_hex=b[pc-0x8000:pc-0x8000+4].hex(),lowPC=pc+4,low_raw_hex=b[pc+4-0x8000:pc+8-0x8000].hex(),materialized_register=15,raw_target_verified=True)
 # A pinned actual source CFG instruction row is required for every old-code stop.
 boundary={};cfgpins=[]
 for name,digest in base['source_files'].items():
  if not name.endswith('-cfg.json'):continue
  path=W/'experiments/tsl9-v4160-startup'/name;assert SHA(path.read_bytes())==digest;d=json.loads(path.read_text());cfgpins.append(dict(path=str(path),sha256=digest,module=name.split('\\')[-1][:-9]))
  for g in d.get('graphs',[]):
   for n in g.get('instructions',[]):boundary.setdefault(n['va'],[]).append(dict(path=str(path),sha256=digest,root=g['entry'],instruction=n))
 graphs=[]
 for entry,symbol in targets.items():
  nodes={};todo=[(entry,None,'entry')];stops=[];outside=[];calls=[];limits=[]
  while todo:
   pc,src,why=todo.pop()
   if pc in nodes:continue
   old=[dict(row,name=name)for name,row in base['allocations'].items()if row['originalVA']<=pc<row['originalVA']+row['bytes']]
   if pc!=entry and old:
    assert len(old)==1 and old[0]['flags']&4 and pc in boundary
    stops.append(dict(sourcePC=src,target=pc,edge_kind=why,existing_allocation=old[0],boundary_CFG_evidence=boundary[pc]));continue
   if pc!=entry and pc in targets:stops.append(dict(sourcePC=src,target=pc,edge_kind=why,other_requested_callback_entry=True));continue
   if not 0x8000<=pc<0x8000+len(b)or pc&1:outside.append(dict(sourcePC=src,target=pc,edge_kind=why));continue
   if len(nodes)>=40000:limits.append(dict(pc=pc,reason='hard_40000_budget'));break
   width,kind,edges,call=h.flow(pc)
   if pc+width>0x8000+len(b):limits.append(dict(pc=pc,reason='instruction_crosses_image_end'));continue
   nodes[pc]=dict(va=pc,bytes=width,raw_hex=b[pc-0x8000:pc-0x8000+width].hex(),flow=kind,successors=edges)
   if call:calls.append(dict(site=pc,**call))
   todo.extend((target,pc,'fallthrough'if target==pc+width and kind!='direct_jump'else'conditional_control'if kind=='conditional_branch'else'explicit_no_link_control')for target in edges)
  ranges=[]
  for pc,n in sorted(nodes.items()):
   if not ranges or ranges[-1]['end_exclusive']!=pc:ranges.append(dict(start=pc,end_exclusive=pc+n['bytes']))
   else:ranges[-1]['end_exclusive']=pc+n['bytes']
  for row in ranges:row.update(bytes=row['end_exclusive']-row['start'],sha256=SHA(b[row['start']-0x8000:row['end_exclusive']-0x8000]))
  argv=[str(h.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000']
  for row in ranges:argv+=['-c','pdj '+str(sum(row['start']<=pc<row['end_exclusive']for pc in nodes))+' @ '+str(row['start'])]
  run=subprocess.run(argv+['-c','q',str(BIN)],capture_output=True,text=True,encoding='utf-8',timeout=60);assert run.returncode==0;dis={n['addr']:n for line in run.stdout.splitlines()if line.strip()for n in json.loads(line)};mismatch=[]
  for pc,n in nodes.items():
   if pc not in dis or dis[pc]['size']!=n['bytes']or dis[pc]['bytes']!=n['raw_hex']or'invalid'in dis[pc]['opcode']:mismatch.append(pc)
   else:n['disassembly']=dis[pc]['opcode']
  covered={v for pc,n in nodes.items()for v in range(pc,pc+n['bytes'])};conflicts=[pc for pc,n in nodes.items()if any(v in nodes for v in range(pc+2,pc+n['bytes'],2))];safe=not(limits or outside or mismatch or conflicts);graphs.append(dict(entry=entry,symbol=symbol,entry_role='original_NOTYPE_codepointer_identity_preserved_with_separate_captured_FUNC_helper',incoming_actual_ELF_relocations=incoming[entry],instructions=[nodes[pc]for pc in sorted(nodes)],reachable_ranges=ranges,reachable_bytes=len(covered),span=dict(start=min(covered),end_exclusive=max(covered)+1,bytes=max(covered)+1-min(covered)),hole_bytes=max(covered)+1-min(covered)-len(covered),calls=calls,indirect_transfer_sites=[dict(originalPC=pc,flow=n['flow'],raw_hex=n['raw_hex'])for pc,n in sorted(nodes.items())if n['flow']in['indirect_call','indirect_tail']],known_code_stop_edges=stops,outside_image_edges=outside,limits=limits,r2_mismatch_sites=mismatch,instruction_overlap_sites=conflicts,safe_bounded_capture_candidate=safe,no_arbitrary_distance_cutoff=True,call_return_is_not_ABI_proof=True,full_original_C_function_extent_proved=False))
 nodes={};owners={}
 for g in graphs:
  for n in g['instructions']:
   if n['va']in nodes:assert nodes[n['va']]['raw_hex']==n['raw_hex']
   nodes[n['va']]=n;owners.setdefault(n['va'],[]).append(g['entry'])
 fragments=[]
 for pc,n in sorted(nodes.items()):
  if not fragments or fragments[-1]['end_exclusive']!=pc or pc in targets:fragments.append(dict(originalVA=pc,end_exclusive=pc+n['bytes'],instruction_starts=[pc]))
  else:fragments[-1]['end_exclusive']=pc+n['bytes'];fragments[-1]['instruction_starts'].append(pc)
 for row in fragments:row.update(bytes=row['end_exclusive']-row['originalVA'],sha256=SHA(b[row['originalVA']-0x8000:row['end_exclusive']-0x8000]),owner_entries=sorted({x for pc in row['instruction_starts']for x in owners[pc]}))
 result=dict(schema='ID2966-two-materialized-callback-body-triage-v1',passed=all(g['safe_bounded_capture_candidate']for g in graphs),source=dict(path=str(BIN),bytes=len(b),sha256=SHA(b)),baseline_receipt=str(BASE),baseline_receipt_sha256=SHA(BASE.read_bytes()),baseline_actual_object=str(obj),baseline_actual_object_sha256=SHA(obj.read_bytes()),baseline_spec=str(SPEC),baseline_spec_sha256=SHA(SPEC.read_bytes()),actual_baseline_allocations=547,actual_baseline_RELA=6258,actual_baseline_UND=63,existing_allocations=base['allocations'],prior_undefined_symbol_identity=spec['expected_undefined_symbols'],graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],physical_fragments=fragments,total_unique_new_bytes=sum(x['bytes']for x in fragments),shared_instruction_starts=[pc for pc,entries in owners.items()if len(entries)>1],all_actual_relocation_references=[row for row in allrefs if row['normalized_target']in targets],all_actual_relocation_scan_count=len(allrefs),all_actual_relocation_type_counts=dict(Counter(row['type']for row in allrefs)),all_actual_relocation_scan_sha256=SHA(json.dumps(allrefs,sort_keys=True,separators=(',',':')).encode()),baseline_CFG_pins=cfgpins,raw_decoder_sha256=SHA(DECODER.read_bytes()),r2_sha256=SHA(h.R2.read_bytes()),network=False,target_executed=False,emulation=False,hardware=False,native_source_generated=False,native_BIN=False)
 (ROOT/'triage.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(passed=result['passed'],roots=2,new_bytes=result['total_unique_new_bytes'],fragments=len(fragments),instructions=len(nodes),holes=[g['hole_bytes']for g in graphs],shared=len(result['shared_instruction_starts']),indirect=[x for g in graphs for x in g['indirect_transfer_sites']],calls=[g['calls']for g in graphs],old_stop_edges=sum(len(g['known_code_stop_edges'])for g in graphs))))
if __name__=='__main__':main()
