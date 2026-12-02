"""Actual ELF direct-UND roots, bounded raw/r2 CFG, no false truncated providers."""
from pathlib import Path
import hashlib,importlib.util,json,struct,subprocess,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
BASE=W/'experiments/tsl9-v4160-startup/build/extension-630c4e02212949b9b3484eb870ae1b82/verification.json'
SPEC=W/'experiments/tsl9-v4160-startup/evidence/direct-expansion-integration.json'
BIN=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DECODER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
ELFPARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
 assert SHA(BASE.read_bytes())=='42c6f3383696ed21eae27ef61631d070379ef84f5de811aff783cc2e07da900a'
 base=json.loads(BASE.read_text());spec=json.loads(SPEC.read_text());assert base['passed']and base['source_files']['evidence\\direct-expansion-integration.json']==SHA(SPEC.read_bytes())
 b=BIN.read_bytes();assert len(b)==76800 and SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';endimage=0x8000+len(b)
 host=module(ELFPARSER,'host_elf');h=module(DECODER,'raw_decoder');h.P=BIN;h.B=b;obj=Path(base['modes']['c']['integrated_object']);assert SHA(obj.read_bytes())==base['modes']['c']['integrated_sha256'];elf=host.ELF(obj)
 direct={};omitted=[]
 for r in elf.relocs:
  if r['type']not in[16,17,44,45]or r['symbol']['index']!=0:continue
  name=r['symbol']['name'];va=spec['expected_undefined_symbols'][name];section=base['allocations'][r['section']];row=dict(section=r['section'],originalPC=section['originalVA']+r['offset'],type=r['type'],target_name=name,target_base=va,addend=r['addend'],target=va+r['addend'])
  if name=='__tsl9v4160_rom_entry':omitted.append(row);continue
  direct.setdefault(name,dict(originalVA=va,incoming_actual_ELF_relocations=[]))['incoming_actual_ELF_relocations'].append(row)
 assert len(direct)==47 and sum(n.startswith('__tsl9v4160_call_')for n in direct)==44 and sum(n.startswith('__tsl9v4160_address_')for n in direct)==3
 def ranges(nodes):
  out=[]
  for i in sorted(nodes,key=lambda i:i['va']):
   if not out or out[-1]['end_exclusive']!=i['va']:out.append(dict(start=i['va'],end_exclusive=i['va']+i['bytes']))
   else:out[-1]['end_exclusive']=i['va']+i['bytes']
  for r in out:r.update(bytes=r['end_exclusive']-r['start'],sha256=SHA(b[r['start']-0x8000:r['end_exclusive']-0x8000]))
  return out
 graphs=[]
 for name,root in sorted(direct.items(),key=lambda z:z[1]['originalVA']):
  entry=root['originalVA'];seen={};todo=[(entry,'entry')];outside=[];calls=[];limit=min(entry+4096,endimage);extensions=[];limits=[]
  while todo:
   pc,why=todo.pop()
   if pc in seen:continue
   if pc==limit and why=='fallthrough'and limit<endimage:
    previous=limit;limit=min(limit+4096,endimage);extensions.append(dict(at=pc,old_end=previous,new_end=limit,reason='linear_or_call_return_fallthrough_not_truncated'));todo.extend(outside);outside=[]
   if not entry<=pc<limit or pc&1:outside.append((pc,why));continue
   if len(seen)>=40000:limits.append(dict(pc=pc,reason='hard_40000_instruction_budget'));break
   try:width,kind,edges,call=h.flow(pc)
   except(struct.error,IndexError):limits.append(dict(pc=pc,reason='decode_outside_image'));continue
   if pc+width>endimage:limits.append(dict(pc=pc,reason='instruction_crosses_image_end'));continue
   seen[pc]=dict(va=pc,bytes=width,raw_hex=b[pc-0x8000:pc-0x8000+width].hex(),flow=kind,successors=edges)
   if call:calls.append(dict(site=pc,**call))
   todo.extend((v,'fallthrough'if v==pc+width and kind!='direct_jump'else'explicit_control')for v in edges)
  runs=ranges(seen.values());argv=[str(h.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000']
  for run in runs:argv+=['-c','pdj '+str(sum(run['start']<=pc<run['end_exclusive']for pc in seen))+' @ '+str(run['start'])]
  argv+=['-c','q',str(BIN)];process=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=60);linear={};parse_error=False
  try:
   for line in process.stdout.splitlines():
    if line.strip():linear.update({i['addr']:i for i in json.loads(line)})
  except(json.JSONDecodeError,TypeError,KeyError):parse_error=True
  mismatches=[]
  for pc,i in seen.items():
   decoded=linear.get(pc)
   if not decoded or decoded['size']!=i['bytes']or decoded['bytes']!=i['raw_hex']:mismatches.append(pc)
   else:i['disassembly']=decoded['opcode']
  unsupported=[pc for pc,i in seen.items()if i['flow']=='unsupported_or_invalid'or'invalid'in i.get('disassembly','invalid')];overlap=[pc for pc,i in seen.items()if any(v in seen for v in range(pc+2,pc+i['bytes'],2))];covered={v for pc,i in seen.items()for v in range(pc,pc+i['bytes'])};end=max(covered)+1;oldover=[]
  for section,old in base['allocations'].items():
   common=[v for v in covered if old['originalVA']<=v<old['originalVA']+old['bytes']]
   if common:oldover.append(dict(section=section,bytes=len(common),start=min(common),end_exclusive=max(common)+1))
  image_linear_stop=[dict(pc=pc,why=why)for pc,why in outside if why=='fallthrough'];safe=not(limits or unsupported or overlap or mismatches or parse_error or process.returncode or image_linear_stop)
  graphs.append(dict(symbol=name,entry=entry,entry_role='original_opaque_NOTYPE_address_requires_separate_captured_FUNC_helper'if name.startswith('__tsl9v4160_address_')else'call_FUNC_entry_fragment_only',incoming_actual_ELF_relocations=root['incoming_actual_ELF_relocations'],span=dict(start=entry,end_exclusive=end,bytes=end-entry,sha256=SHA(b[entry-0x8000:end-0x8000])),reachable_ranges=runs,reachable_bytes=len(covered),hole_bytes=end-entry-len(covered),instructions=[seen[pc]for pc in sorted(seen)],calls=calls,outside_local_domain_edges=[dict(target=pc,edge_kind=why)for pc,why in sorted(set(outside))],linear_domain_extensions=extensions,limits=limits,unsupported_sites=unsupported,instruction_overlap_sites=overlap,r2_mismatch_sites=mismatches,r2_parse_error=parse_error,r2_exit=process.returncode,unclosed_linear_boundary=image_linear_stop,existing_allocation_overlaps=oldover,safe_bounded_capture_candidate=safe,call_return_assumption_not_ABI_proof=True,full_original_function_extent_proved=False))
 # Actual reachable byte/instruction overlap, across all requested roots.
 pairs=[]
 for ix,a in enumerate(graphs):
  av={v for i in a['instructions']for v in range(i['va'],i['va']+i['bytes'])};an={i['va']:i['bytes']for i in a['instructions']}
  for z in graphs[ix+1:]:
   if max(a['entry'],z['entry'])>=min(a['span']['end_exclusive'],z['span']['end_exclusive']):continue
   zv={v for i in z['instructions']for v in range(i['va'],i['va']+i['bytes'])};common=av&zv
   if common:
    zn={i['va']:i['bytes']for i in z['instructions']};conflict=any(v in zv and(v not in zn or zn[v]!=n)for v,n in an.items())or any(v in av and(v not in an or an[v]!=n)for v,n in zn.items());pairs.append(dict(a=a['entry'],b=z['entry'],shared_bytes=len(common),instruction_boundary_conflict=conflict,shared_instruction_starts=sorted(set(an)&set(zn))))
 providers=[]
 for sym in elf.symbols:
  if sym['binding']!=1 or not 0<sym['index']<len(elf.sections):continue
  section=elf.sections[sym['index']]['name']
  if section in base['allocations']:providers.append(dict(name=sym['name'],originalVA=base['allocations'][section]['originalVA']+sym['value'],elf_type=sym['type'],size=sym['size'],section=section))
 result=dict(schema='ID2966-actual47-direct-identity-triage-v1',source=dict(path=str(BIN),bytes=len(b),sha256=SHA(b)),model_base=0x8000,baseline_receipt=str(BASE),baseline_receipt_sha256=SHA(BASE.read_bytes()),frontier_spec_path=str(SPEC),frontier_spec_sha256=SHA(SPEC.read_bytes()),baseline_actual_object=str(obj),baseline_actual_object_sha256=SHA(obj.read_bytes()),existing_allocations=base['allocations'],baseline_real_symbols=providers,prior_undefined_symbol_identity=spec['expected_undefined_symbols'],omitted_ROM_direct_edges=omitted,raw_decoder_sha256=SHA(DECODER.read_bytes()),r2_sha256=SHA(h.R2.read_bytes()),graphs=graphs,root_count=47,pairwise_reachable_overlaps=pairs,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 (ROOT/'triage.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(roots=47,candidates=sum(g['safe_bounded_capture_candidate']for g in graphs),graphs_with_holes=sum(bool(g['hole_bytes'])for g in graphs),existing_overlap_roots=sum(bool(g['existing_allocation_overlaps'])for g in graphs),root_shared_pairs=len(pairs),linear_extended_roots=sum(bool(g['linear_domain_extensions'])for g in graphs),unsafe=[dict(entry=g['entry'],limits=g['limits'],unsupported=g['unsupported_sites'],r2=g['r2_mismatch_sites'],linear=g['unclosed_linear_boundary'])for g in graphs if not g['safe_bounded_capture_candidate']])))

if __name__=='__main__':main()
