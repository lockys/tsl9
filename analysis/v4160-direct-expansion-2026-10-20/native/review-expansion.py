"""Partition all current 71 direct UND into reachable physical instruction fragments."""
from pathlib import Path
import hashlib,importlib.util,json,sys,subprocess
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
INV=W/'apk-analysis/tsl9-v4160-frontier-2026-10-20/inventory/inventory.json'
SPEC=W/'experiments/tsl9-v4160-startup/evidence/frontier-integration.json'
BASE=W/'experiments/tsl9-v4160-startup/build/extension-3218cddfb4a445f7b6bc48cbcea9144f/verification.json'
DECODER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
ELFPARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
 assert SHA(INV.read_bytes())=='90d0811af197fb1ecacbd830bd03cee48a09e8ebaa4139536c763e7ac6274583'
 assert SHA(BASE.read_bytes())=='c24635aae7a2ef36f8322e313a5fb5f8eec85d9976a1c41d2e4c06a3133ddefc'
 inv=json.loads(INV.read_text());base=json.loads(BASE.read_text());spec=json.loads(SPEC.read_text());assert base['passed'] and base['source_files']['evidence\\frontier-integration.json']==SHA(SPEC.read_bytes())
 p=Path(inv['source']['path']);b=p.read_bytes();assert SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 targets={n:v for n,v in spec['expected_undefined_symbols'].items() if n.startswith('__tsl9v4160_call_')};assert len(targets)==71
 h=module(DECODER,'raw_decoder');h.P=p;h.B=b;old={g['entry']:g for g in inv['graphs']};new=json.loads((ROOT/'new-entry-triage.json').read_text());fresh={g['entry']:g for g in new};assert set(fresh)=={0x18f56,0x19106,0x19b56}
 certificate_path=ROOT.parent/'dispatch-review/proof.json';assert SHA(certificate_path.read_bytes())=='652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9';certificate=json.loads(certificate_path.read_text());assert certificate['passed'] and certificate['firmware_sha256']==SHA(b)
 assert SHA(Path(certificate['hostchecker']['path']).read_bytes())==certificate['hostchecker']['sha256']=='8f7469d2232fa74fb4fdf59a0010e5ec9ece43acc0abde986289bfaba9f0ea9c'
 assert(certificate['span_start'],certificate['span_end_exclusive'],certificate['table_start'],certificate['table_end_exclusive'],certificate['table_bytes'])==(0x8520,0x85c8,0x855a,0x8598,62)
 assert SHA(b[0x55a:0x598])==certificate['table_sha256']=='125333b74697d6139fe68f57c01e0f53ca7cea2a17c957051d7b98efd8fa0de0'
 first_targets=[r['target']for r in certificate['first_dispatch']['finite_targets']];second_targets=[r['target']for r in certificate['second_dispatch']['finite_targets']]
 assert set(first_targets)==set(range(0x855a,0x8597,4))and set(second_targets)==set(range(0x855a,0x8593,4))
 assert certificate['first_dispatch']['domain']==[0,15]and certificate['second_dispatch']['domain']==[1,15]and certificate['second_dispatch']['link_RA']==0x85ba
 rp=subprocess.run([str(h.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000','-c','pdj 55 @ 0x8520','-c','q',str(p)],capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);r2={i['addr']:i for i in json.loads(rp.stdout)};supplement=[]
 for row in certificate['partition']:
  pc=row['PC'];assert r2[pc]['bytes']==row['bytes']and r2[pc]['size']==row['size'];assert bytes.fromhex(row['bytes'])==b[pc-0x8000:pc-0x8000+row['size']]
  if 0x855a<=pc<0x8598:
   width,flow,edges,call=h.flow(pc);assert width==row['size'];supplement.append(dict(va=pc,bytes=width,flow=flow,successors=edges,raw_hex=row['bytes'],disassembly=r2[pc]['opcode'],reachability_source='independent_bounded_PC_dispatch_certificate'))
 assert len(supplement)==16 and sum(i['bytes']for i in supplement)==62
 def ranges(nodes):
  runs=[]
  for i in sorted(nodes,key=lambda x:x['va']):
   if not runs or runs[-1][1]!=i['va']:runs.append([i['va'],i['va']+i['bytes']])
   else:runs[-1][1]+=i['bytes']
  return [dict(start=a,end_exclusive=z,bytes=z-a,sha256=SHA(b[a-0x8000:z-0x8000]))for a,z in runs]
 graphs=[];allnodes={};owners={};overlap=[];insbytes={}
 for name,entry in sorted(targets.items(),key=lambda z:z[1]):
  if entry in old:
   g=old[entry];assert g['raw_CFG_complete_within_declared_domain'] and not g['limits'] and not g['unsupported_sites'] and not g['r2_byte_or_boundary_mismatches'];provenance='sealed_inventory_raw_bit_and_r2'
   ins=g['instructions'];span=g['span'];outside=g['outside_local_domain_targets'];calls=g['calls']
   if entry==0x8520:ins=sorted(ins+supplement,key=lambda i:i['va']);provenance='sealed_inventory_plus_certified_local_dispatch_targets'
  else:
   g=fresh[entry];assert not g['direct_edges_outside_bound'];provenance='fresh_original_bit_and_r2';ins=g['instructions'];e=g['captured_extent'];span=dict(start=entry,end_exclusive=e['end_exclusive'],bytes=e['bytes'],sha256=e['sha256']);outside=g['direct_edges_outside_bound'];calls=g['calls']
  for i in ins:
   pc=i['va'];width,kind,edges,call=h.flow(pc);assert (width,kind,edges)==(i['bytes'],i['flow'],i['successors']);assert i['flow']!='unsupported_or_invalid' and 'invalid'not in i['disassembly'];assert bytes.fromhex(i['raw_hex'])==b[pc-0x8000:pc-0x8000+width]
   if pc in allnodes:assert allnodes[pc]['raw_hex']==i['raw_hex'] and allnodes[pc]['bytes']==width
   allnodes[pc]=i;owners.setdefault(pc,[]).append(entry)
   for at in range(pc,pc+width):
    assert at not in insbytes or insbytes[at]==pc;insbytes[at]=pc
  rg=ranges(ins);reachable=sum(x['bytes']for x in rg)
  graphs.append(dict(symbol=name,entry=entry,source_graph=provenance,span=span,reachable_ranges=rg,reachable_bytes=reachable,hole_bytes=span['bytes']-reachable,instructions=ins,calls=calls,outside_local_domain_targets=outside,call_return_is_inventory_assumption=True,full_original_function_extent_proved=False))
 entries=set(targets.values());fragments=[]
 for pc,i in sorted(allnodes.items()):
  if not fragments or fragments[-1]['end_exclusive']!=pc or pc in entries:fragments.append(dict(originalVA=pc,end_exclusive=pc+i['bytes'],instruction_starts=[pc]))
  else:fragments[-1]['end_exclusive']=pc+i['bytes'];fragments[-1]['instruction_starts'].append(pc)
 for f in fragments:
  f['bytes']=f['end_exclusive']-f['originalVA'];f['sha256']=SHA(b[f['originalVA']-0x8000:f['end_exclusive']-0x8000]);f['owner_entries']=sorted({e for pc in f['instruction_starts']for e in owners[pc]});f['entry_symbols']=[n for n,va in targets.items()if va==f['originalVA']];f['role']='entry_fragment' if f['entry_symbols'] else 'cold_reachable_fragment_no_source_function_type'
  for name,sec in base['allocations'].items():
   if max(f['originalVA'],sec['originalVA'])<min(f['end_exclusive'],sec['originalVA']+sec['bytes']):overlap.append(dict(fragment=f['originalVA'],old_section=name))
 assert not overlap and sum(f['bytes']for f in fragments)==len(insbytes)
 ep=module(ELFPARSER,'elf_parser');obj=Path(base['modes']['c']['integrated_object']);assert SHA(obj.read_bytes())==base['modes']['c']['integrated_sha256'];elf=ep.ELF(obj);providers=[]
 for sym in elf.symbols:
  if sym['binding']!=1 or not 0<sym['index']<len(elf.sections):continue
  section=elf.sections[sym['index']]['name']
  if section not in base['allocations']:continue
  providers.append(dict(name=sym['name'],originalVA=base['allocations'][section]['originalVA']+sym['value'],elf_type=sym['type'],size=sym['size'],section=section))
 prior_roles={}
 for filename in ['vector-plan.json','callee-plan.json','main-plan.json','core-flow-plan.json','initialization-plan.json','callback-plan.json','readonly-data-plan.json','frontier-plan.json']:
  pp=SPEC.parent/filename;plan=json.loads(pp.read_text())
  for name,meta in plan.get('expected_undefined_symbols',{}).items():
   if name not in spec['expected_undefined_symbols']:continue
   if isinstance(meta,dict):prior_roles.setdefault(name,[]).append(dict(plan_path=str(pp),plan_sha256=SHA(pp.read_bytes()),metadata=meta))
 result=dict(schema='ID2966-all71-direct-fragment-CFG-v1',passed=True,source=dict(path=str(p),bytes=len(b),sha256=SHA(b)),model_base=0x8000,sealed_inventory_sha256=SHA(INV.read_bytes()),frontier_spec_path=str(SPEC),frontier_spec_sha256=SHA(SPEC.read_bytes()),baseline_receipt=str(BASE),baseline_receipt_sha256=SHA(BASE.read_bytes()),existing_allocations=base['allocations'],baseline_actual_object=str(obj),baseline_actual_object_sha256=SHA(obj.read_bytes()),baseline_real_symbols=providers,prior_undefined_symbol_identity=spec['expected_undefined_symbols'],raw_decoder_sha256=SHA(DECODER.read_bytes()),r2_sha256=SHA(h.R2.read_bytes()),fresh_three_graphs_sha256=SHA((ROOT/'new-entry-triage.json').read_bytes()),graphs=graphs,physical_fragments=fragments,total_captured_bytes=len(insbytes),entry_count=len(graphs),reused_sealed_graphs=sum(g['source_graph'].startswith('sealed')for g in graphs),fresh_graphs=3,overlaps_with_baseline=overlap,unique_instruction_count=len(allnodes),indirect_transfer_sites=[dict(entry=g['entry'],site=i['va'],flow=i['flow'],pointer_value_unknown=True,target_ABI_unknown=True)for g in graphs for i in g['instructions']if i['flow']in['indirect_call','indirect_tail']],source_C_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 result['prior_UND_role_evidence']=prior_roles
 result['local_dispatch_certificate']=dict(path=str(certificate_path),sha256=SHA(certificate_path.read_bytes()),hostchecker=certificate['hostchecker'],table_sha256=certificate['table_sha256'],old_sealed_subgraph=old[0x8520],newly_reachable_instructions=supplement,first_dispatch=certificate['first_dispatch'],second_dispatch=certificate['second_dispatch'],computed_CFG_edges=certificate['computed_CFG_edges'],proof_is_static_not_execution=True,fixed_original_VA_witness_only=True,arbitrary_fragment_relocation_safe_not_claimed=True)
 for site in result['indirect_transfer_sites']:
  if site['site']in[0x8556,0x85b6]:site.update(kind='certified_bounded_local_PC_dispatch',finite_local_targets=first_targets if site['site']==0x8556 else second_targets,pointer_value_unknown=False,selected_target_is_input_dependent=True,local_dispatch_domain_proved=True)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(entries=len(graphs),bytes=len(insbytes),fragments=len(fragments),cold_fragments=sum(not f['entry_symbols']for f in fragments),graphs_with_holes=sum(bool(g['hole_bytes'])for g in graphs),graphs_with_external_edges=sum(bool(g['outside_local_domain_targets'])for g in graphs),overlaps=overlap,reused=result['reused_sealed_graphs'],fresh=3)))

if __name__=='__main__':main()
