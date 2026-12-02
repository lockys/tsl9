"""Confirmed materialized codepointer roots, bounded raw/r2 CFG and direct closure."""
from pathlib import Path
import collections,hashlib,importlib.util,json,runpy,struct,subprocess,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';SHA=lambda b:hashlib.sha256(b).hexdigest()
BASE=PROJECT/'build/data-anchor-extension-62eb9a5b02134b3e98aed253d3c82cc6/verification.json';FIRMWARE=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';DECODER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
SEED_PROOF=HERE.parent/'consumer-proof/seeds.json'
SEED_SHA='5a762db08b49c6664502b4a899539de945dac3d9e6712ce2f361fed8db96c46a'
assert SHA(SEED_PROOF.read_bytes())==SEED_SHA
SEEDS=[row['address']for row in json.loads(SEED_PROOF.read_text())['confirmed_callable_seeds']]
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
 assert SHA(BASE.read_bytes())=='7a679a95e4a07e12d3a72e1b1a363780801940d517c621774f843bd7eda3b4dc';baseline=json.loads(BASE.read_text());assert baseline['passed']and len(baseline['allocations'])==550;host=runpy.run_path(str(PROJECT/'verify.py'));ELF=host['ELF'];flow=load(DECODER,'rawflow');raw=FIRMWARE.read_bytes();assert SHA(raw)==baseline['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';flow.B=raw;flow.P=FIRMWARE
 objpath=Path(baseline['modes']['c']['integrated_object']);elf=ELF(objpath);witness=ELF(BASE.parent/'c/ADDRESS-WITNESS-ONLY.elf');assert SHA(elf.raw)==baseline['modes']['c']['integrated_sha256']and SHA(witness.raw)==baseline['modes']['c']['numeric_witness_sha256'];assert len(elf.relocations)==6302;alloc=baseline['allocations'];prior={n:witness.symbol[n]['value']for n in baseline['modes']['c']['undefined_symbols']};assert len(prior)==60;requested={va:'__tsl9v4160_address_'+format(va,'x')for va in SEEDS};assert all(prior[n]==va and elf.symbol[n]['type']==0 and elf.symbol[n]['index']==0 for va,n in requested.items())
 providers=[]
 for s in elf.symbols:
  if s['bind']==1 and 0<s['index']<len(elf.sections)and elf.sections[s['index']]['name']in alloc:
   sec=elf.sections[s['index']]['name'];providers.append(dict(name=s['name'],originalVA=alloc[sec]['originalVA']+s['value'],elf_type=s['type'],size=s['size'],section=sec,section_offset=s['value']))
 def normalize(r):
  s=elf.symbols[r['symbol_index']]
  if s['index']==0:return (prior[s['name']]if s['name']else 0)+r['addend']
  if s['index']==0xfff1:return s['value']+r['addend']
  return alloc[elf.sections[s['index']]['name']]['originalVA']+s['value']+r['addend']
 allrefs=[dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],source_section=r['section'],offset=r['offset'],type=r['type'],symbol=r['target'],symbol_type=elf.symbols[r['symbol_index']]['type'],symbol_shndx=elf.symbols[r['symbol_index']]['index'],addend=r['addend'],normalized_target=normalize(r))for r in elf.relocations]
 pins={};receiptpins=[];oldboundary={};plans=[]
 def chain(path):
  r=json.loads(path.read_text());receiptpins.append(dict(path=str(path),sha256=SHA(path.read_bytes())))
  for name,digest in r['source_files'].items():
   p=PROJECT/name;assert SHA(p.read_bytes())==digest
   if p.suffix=='.json':pins[str(p)]=digest
  if 'baseline_receipt'in r:
   p=Path(r['baseline_receipt']);assert SHA(p.read_bytes())==r['baseline_receipt_sha256'];chain(p)
 chain(BASE)
 for name,digest in pins.items():
  p=Path(name)
  if p.name.endswith('-plan.json'):plans.append((p,digest,json.loads(p.read_text())))
  if not p.name.endswith('-cfg.json'):continue
  d=json.loads(p.read_text());candidates=[(g.get('entry'),g.get('instructions',[]))for g in d.get('graphs',[])];candidates.append((None,d.get('instructions',[])))
  for owner,rows in candidates:
   for n in rows:
    pc=n.get('va')
    if pc is None:continue
    assert n['raw_hex']==raw[pc-0x8000:pc-0x8000+n['bytes']].hex();oldboundary.setdefault(pc,[]).append(dict(path=str(p),sha256=digest,root=owner,instruction=n))
 roles={}
 for p,digest,plan in plans:
  for n,m in plan.get('expected_undefined_symbols',{}).items():
   if n in prior and isinstance(m,dict):roles.setdefault(n,[]).append(dict(plan_path=str(p),plan_sha256=digest,metadata={k:m[k]for k in ('originalVA','role','reference_roles')if k in m}))
 def existing(pc):return [dict(s,name=n)for n,s in alloc.items()if s['originalVA']<=pc<s['originalVA']+s['bytes']]
 graphs=[];targets=dict(requested);pending=list(requested);done=set();global_call_sites=[]
 while pending:
  entry=pending.pop(0)
  if entry in done:continue
  done.add(entry);nodes={};todo=[(entry,None,'entry')];stops=[];outside=[];calls=[];limits=[];unsupported=[]
  while todo:
   pc,src,why=todo.pop()
   if pc in nodes:continue
   old=existing(pc)
   if old:
    assert len(old)==1 and old[0]['kind']=='code';exact=[p for p in providers if p['originalVA']==pc and p['elf_type']==2];assert pc in oldboundary or exact
    stops.append(dict(sourcePC=src,target=pc,edge_kind=why,existing_allocation=old[0],boundary_CFG_evidence=oldboundary.get(pc,[]),exact_actual_entry_providers=exact));continue
   if pc!=entry and pc in targets:stops.append(dict(sourcePC=src,target=pc,edge_kind=why,other_requested_entry=True));continue
   if not 0x8000<=pc<0x8000+len(raw)or pc&1:outside.append(dict(sourcePC=src,target=pc,edge_kind=why));continue
   if len(nodes)>=40000:limits.append(dict(pc=pc,reason='hard40000_no_provider_if_hit'));break
   width,kind,edges,call=flow.flow(pc)
   if pc+width>0x8000+len(raw):limits.append(dict(pc=pc,reason='instruction_crosses_image_end'));continue
   if kind in ('unsupported_or_invalid','exception_instruction'):unsupported.append(dict(pc=pc,kind=kind))
   nodes[pc]=dict(va=pc,bytes=width,raw_hex=raw[pc-0x8000:pc-0x8000+width].hex(),flow=kind,successors=edges)
   if call:
    calls.append(dict(site=pc,**call));global_call_sites.append(dict(site=pc,**call))
    if 'target'in call:
     target=call['target'];known=existing(target)
     if 0x8000<=target<0x8000+len(raw)and not known and target not in targets:
      oldnames=sorted(n for n,va in prior.items()if va==target);targets[target]=oldnames[0]if oldnames else'__tsl9v4160_call_'+format(target,'x');pending.append(target)
   todo.extend((t,pc,'fallthrough'if t==pc+width and kind!='direct_jump'else'conditional_control'if kind=='conditional_branch'else'explicit_no_link_control')for t in edges)
  ranges=[]
  for pc,n in sorted(nodes.items()):
   if not ranges or ranges[-1]['end_exclusive']!=pc:ranges.append(dict(start=pc,end_exclusive=pc+n['bytes']))
   else:ranges[-1]['end_exclusive']=pc+n['bytes']
  for r in ranges:r.update(bytes=r['end_exclusive']-r['start'],sha256=SHA(raw[r['start']-0x8000:r['end_exclusive']-0x8000]))
  mismatch=[];argv=[str(flow.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000']
  for r in ranges:argv+=['-c','pdj '+str(sum(r['start']<=pc<r['end_exclusive']for pc in nodes))+' @ '+str(r['start'])]
  if ranges:
   run=subprocess.run(argv+['-c','q',str(FIRMWARE)],capture_output=True,text=True,encoding='utf-8',timeout=90);assert run.returncode==0;dis={n['addr']:n for line in run.stdout.splitlines()if line.strip()for n in json.loads(line)}
   for pc,n in nodes.items():
    if pc not in dis or dis[pc]['size']!=n['bytes']or dis[pc]['bytes']!=n['raw_hex']or'invalid'in dis[pc]['opcode']:mismatch.append(pc)
    else:n['disassembly']=dis[pc]['opcode']
  covered={v for pc,n in nodes.items()for v in range(pc,pc+n['bytes'])};conflicts=[pc for pc,n in nodes.items()if any(v in nodes for v in range(pc+2,pc+n['bytes'],2))];span=(max(covered)+1-min(covered))if covered else 0;safe=not(limits or outside or mismatch or conflicts or unsupported)
  graphs.append(dict(entry=entry,symbol=targets[entry],root_kind='confirmed_materialized_callable_seed'if entry in requested else'necessary_direct_callee',instructions=[nodes[pc]for pc in sorted(nodes)],reachable_ranges=ranges,reachable_bytes=len(covered),span_bytes=span,hole_bytes=span-len(covered),calls=calls,indirect_transfer_sites=[dict(originalPC=pc,flow=n['flow'],raw_hex=n['raw_hex'])for pc,n in sorted(nodes.items())if n['flow']in('indirect_call','indirect_tail')],known_code_stop_edges=stops,outside_image_edges=outside,limits=limits,unsupported_sites=unsupported,r2_mismatch_sites=mismatch,instruction_overlap_sites=conflicts,safe_bounded_capture_candidate=safe,no_arbitrary_distance_cutoff=True,full_original_C_function_extent_proved=False))
 nodes={};owners={}
 for g in graphs:
  for n in g['instructions']:
   if n['va']in nodes:assert nodes[n['va']]['raw_hex']==n['raw_hex']
   nodes[n['va']]=n;owners.setdefault(n['va'],[]).append(g['entry'])
 fragments=[]
 for pc,n in sorted(nodes.items()):
  if not fragments or fragments[-1]['end_exclusive']!=pc or pc in targets:fragments.append(dict(originalVA=pc,end_exclusive=pc+n['bytes'],instruction_starts=[pc]))
  else:fragments[-1]['end_exclusive']=pc+n['bytes'];fragments[-1]['instruction_starts'].append(pc)
 for f in fragments:f.update(bytes=f['end_exclusive']-f['originalVA'],sha256=SHA(raw[f['originalVA']-0x8000:f['end_exclusive']-0x8000]),owner_entries=sorted({x for pc in f['instruction_starts']for x in owners[pc]}))
 controls=[];pairs=[];special=[]
 for pc,n in sorted(nodes.items()):
  width,kind,edges,call=flow.flow(pc)
  if kind in ('conditional_branch','direct_jump'):controls.append(dict(sourcePC=pc,target=edges[0],kind=kind))
  if call and 'target'in call:controls.append(dict(sourcePC=pc,target=call['target'],kind=kind))
  bits=int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
  if width==4 and bits&127==0x17:
   low=int.from_bytes(raw[pc+4-0x8000:pc+8-0x8000],'little');rd=bits>>7&31;op=low&127
   if pc+4 in nodes and op in(3,0x13,0x23)and low>>15&31==rd:
    immediate=((low>>25<<5)|(low>>7&31))if op==0x23 else low>>20;target=(pc+flow.S(bits&0xfffff000,32)+flow.S(immediate,12))&0xffffffff;pairs.append(dict(highPC=pc,lowPC=pc+4,target=target,low_type='S'if op==0x23 else'I',high_raw_hex=n['raw_hex'],low_raw_hex=nodes[pc+4]['raw_hex']))
   else:special.append(dict(highPC=pc,high_raw_hex=n['raw_hex'],following_raw_hex=raw[pc+4-0x8000:pc+12-0x8000].hex(),original_numeric_high=(pc+flow.S(bits&0xfffff000,32))&0xffffffff))
 effect=dict(new_direct_targets_into_consumer=[x for x in controls if 0xf9ec<=x['target']<0xfa24],new_linear_fallthrough_into_consumer=[dict(sourcePC=pc,target=pc+n['bytes'])for pc,n in nodes.items()if n['flow']=='linear'and 0xf9ec<=pc+n['bytes']<0xfa24],new_numeric_anchor_materializations=[x for x in pairs if x['target']==0x1ab58],new_materializations_into_consumer=[x for x in pairs if 0xf9ec<=x['target']<0xfa24],new_relative32_entries=[],new_unknown_indirect_sites=[x for g in graphs for x in g['indirect_transfer_sites']],existing_anchor_contract_covers_arbitrary_dynamic_callers=False)
 output=dict(confirmed_callable_seed_proof=dict(path=str(SEED_PROOF),sha256=SEED_SHA),schema='ID2966-materialized-callable-body-native-triage-v1',passed=all(g['safe_bounded_capture_candidate']for g in graphs),source=dict(path=str(FIRMWARE),sha256=SHA(raw),bytes=len(raw)),baseline_receipt=str(BASE),baseline_receipt_sha256=SHA(BASE.read_bytes()),baseline_actual_object=str(objpath),baseline_actual_object_sha256=SHA(elf.raw),baseline_spec=str(PROJECT/'evidence/data-anchor-integration.json'),baseline_spec_sha256=SHA((PROJECT/'evidence/data-anchor-integration.json').read_bytes()),actual_baseline_allocations=550,actual_baseline_RELA=6302,actual_baseline_UND=60,existing_allocations=alloc,prior_undefined_symbol_identity=prior,prior_UND_role_evidence=roles,baseline_real_symbols=providers,requested_entry_symbols=[dict(name=n,originalVA=va)for va,n in requested.items()],all_entry_symbols=[dict(name=n,originalVA=va)for va,n in targets.items()],appended_followup_roots=[va for va in targets if va not in requested],graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],physical_fragments=fragments,total_unique_new_bytes=sum(f['bytes']for f in fragments),normal_PCREL_pairs=pairs,special_AUIPC=special,direct_controls=controls,shared_instruction_starts=[pc for pc,o in owners.items()if len(o)>1],all_incoming_actual_references=[x for x in allrefs if x['normalized_target']in targets],all_actual_RELA_count=len(allrefs),old_CFG_pins=[dict(path=p,sha256=d)for p,d in pins.items()if p.endswith('-cfg.json')],receipt_chain=receiptpins,existing_data_anchor_impact=effect,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 (HERE/'body-triage.json').write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(dict(passed=output['passed'],requested_roots=len(requested),followups=output['appended_followup_roots'],code=output['total_unique_new_bytes'],fragments=len(fragments),instructions=len(nodes),pairs=len(pairs),special_AUIPC=len(special),indirect=effect['new_unknown_indirect_sites'],anchor_related=[effect[k]for k in ('new_direct_targets_into_consumer','new_linear_fallthrough_into_consumer','new_numeric_anchor_materializations','new_materializations_into_consumer')],limits=[g['limits']for g in graphs if g['limits']],unsupported=[g['unsupported_sites']for g in graphs if g['unsupported_sites']])) )
if __name__=='__main__':main()
