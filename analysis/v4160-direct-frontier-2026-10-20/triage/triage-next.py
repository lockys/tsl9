"""Actual ELF direct-UND roots, bounded raw/r2 CFG, no false truncated providers."""
from pathlib import Path
import hashlib,importlib.util,json,struct,subprocess,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
BASE=W/'experiments/tsl9-v4160-startup/build/table-extension-fbd62902b4e24698974e11070d800cfb/verification.json'
SPEC=W/'experiments/tsl9-v4160-startup/evidence/direct-followup-integration.json'
EXPECTED=dict(roots=84,allocations=453,UND=145,non_direct=60,relocations=5765,code=49562,RO=2688,receipt_sha256='6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25',object_sha256='5d6b36e2c1ea29d3749b8e556f3f582ff8fff26499c5124ced31c0d8ab475524')
BIN=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DECODER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
ELFPARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def encoded_control(source,pc,typ):
 h=struct.unpack_from('<H',source,pc-0x8000)[0];sx=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
 if typ in[16,17]:
  w=struct.unpack_from('<I',source,pc-0x8000)[0];assert h&3==3 and w&127==(0x63 if typ==16 else 0x6f)
  if typ==17:delta=sx(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21)
  else:delta=sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13)
 else:
  assert h&3==1 and h>>13 in([6,7]if typ==44 else[1,5])
  if typ==45:delta=sx(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)
  else:delta=sx(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9)
 return pc+delta

def main():
 assert SHA(BASE.read_bytes())==EXPECTED['receipt_sha256']
 base=json.loads(BASE.read_text());spec=json.loads(SPEC.read_text());assert base['passed']and base['source_files']['evidence\\direct-followup-integration.json']==SHA(SPEC.read_bytes())
 b=BIN.read_bytes();assert len(b)==76800 and SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';endimage=0x8000+len(b)
 host=module(ELFPARSER,'host_elf');h=module(DECODER,'raw_decoder');h.P=BIN;h.B=b;obj=Path(base['modes']['c']['integrated_object']);assert SHA(obj.read_bytes())==base['modes']['c']['integrated_sha256']==EXPECTED['object_sha256'];elf=host.ELF(obj)
 assert len(elf.relocs)==EXPECTED['relocations']and base['modes']['c']['code_bytes']==EXPECTED['code']and base['modes']['c']['RO_bytes']==EXPECTED['RO']
 direct={};omitted=[]
 for r in elf.relocs:
  if r['type']not in[16,17,44,45]or r['symbol']['index']!=0:continue
  name=r['symbol']['name'];va=spec['expected_undefined_symbols'][name];section=base['allocations'][r['section']];pc=section['originalVA']+r['offset'];assert encoded_control(b,pc,r['type'])==va+r['addend'];row=dict(section=r['section'],originalPC=pc,type=r['type'],target_name=name,target_base=va,addend=r['addend'],target=va+r['addend'],original_bits_target_verified=True)
  if name=='__tsl9v4160_rom_entry':omitted.append(row);continue
  target=va+r['addend'];item=direct.setdefault(name,dict(originalVA=target,identity_base_originalVA=va,incoming_actual_ELF_relocations=[]));assert item['originalVA']==target,'same identity has multiple direct targets';item['incoming_actual_ELF_relocations'].append(row)
 assert len(direct)==EXPECTED['roots']
 assert len(base['allocations'])==EXPECTED['allocations'] and base['schema']=='ID2966-native-table-extension-v1'
 und={s['name']for s in elf.symbols if s['name']and s['index']==0};assert und==set(spec['expected_undefined_symbols'])and len(und)==EXPECTED['UND']
 nondirect=sorted(und-set(direct)-{r['target_name']for r in omitted});assert len(nondirect)==EXPECTED['non_direct']
 def ranges(nodes):
  out=[]
  for i in sorted(nodes,key=lambda i:i['va']):
   if not out or out[-1]['end_exclusive']!=i['va']:out.append(dict(start=i['va'],end_exclusive=i['va']+i['bytes']))
   else:out[-1]['end_exclusive']=i['va']+i['bytes']
  for r in out:r.update(bytes=r['end_exclusive']-r['start'],sha256=SHA(b[r['start']-0x8000:r['end_exclusive']-0x8000]))
  return out
 graphs=[]
 for name,root in sorted(direct.items(),key=lambda z:z[1]['originalVA']):
  entry=root['originalVA'];seen={};todo=[(entry,'entry')];outside=[];calls=[];extensions=[];limits=[]
  # Scope ends at a real known entry/storage boundary, never an arbitrary distance.
  known_after=[v['originalVA']for v in direct.values()if v['originalVA']>entry]+[v['originalVA']for v in base['allocations'].values()if v['originalVA']>entry]
  local_end=min(known_after+[endimage]);limit=endimage
  while todo:
   pc,why=todo.pop()
   if pc in seen:continue
   if why=='explicit_control'and not entry<=pc<local_end:
    outside.append((pc,why));continue
   if not 0x8000<=pc<endimage or pc&1:outside.append((pc,why));continue
   if len(seen)>=40000:limits.append(dict(pc=pc,reason='hard_40000_instruction_budget'));break
   try:width,kind,edges,call=h.flow(pc)
   except(struct.error,IndexError):limits.append(dict(pc=pc,reason='decode_outside_image'));continue
   if pc+width>endimage:limits.append(dict(pc=pc,reason='instruction_crosses_image_end'));continue
   seen[pc]=dict(va=pc,bytes=width,raw_hex=b[pc-0x8000:pc-0x8000+width].hex(),flow=kind,successors=edges)
   if call:calls.append(dict(site=pc,**call))
   todo.extend((v,'fallthrough'if v==pc+width and kind!='direct_jump'else('conditional_control'if kind=='conditional_branch'else'explicit_control'))for v in edges)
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
  indirect=[dict(originalPC=pc,flow=i['flow'],raw_hex=i['raw_hex'],pointer_target_and_ABI_unknown=True)for pc,i in sorted(seen.items())if i['flow']in['indirect_tail','indirect_call']]
  graphs.append(dict(symbol=name,entry=entry,entry_role='original_opaque_NOTYPE_address_requires_separate_captured_FUNC_helper'if name.startswith('__tsl9v4160_address_')else'call_FUNC_entry_fragment_only',incoming_actual_ELF_relocations=root['incoming_actual_ELF_relocations'],span=dict(start=entry,end_exclusive=end,bytes=end-entry,sha256=SHA(b[entry-0x8000:end-0x8000])),reachable_ranges=runs,reachable_bytes=len(covered),hole_bytes=end-entry-len(covered),instructions=[seen[pc]for pc in sorted(seen)],calls=calls,indirect_transfer_sites=indirect,outside_local_domain_edges=[dict(target=pc,edge_kind=why)for pc,why in sorted(set(outside))],capture_scope_end_exclusive=local_end,capture_scope_policy='actual_next_requested_entry_or_actual_storage_start; all conditional/fallthrough paths followed in-image; outward no-link jumps recorded for required-provider/followup ledger; no distance cutoff',linear_domain_extensions=extensions,limits=limits,unsupported_sites=unsupported,instruction_overlap_sites=overlap,r2_mismatch_sites=mismatches,r2_parse_error=parse_error,r2_exit=process.returncode,unclosed_linear_boundary=image_linear_stop,existing_allocation_overlaps=oldover,safe_bounded_capture_candidate=safe,call_return_assumption_not_ABI_proof=True,full_original_function_extent_proved=False))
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
 result=dict(schema='ID2966-actual84-direct-frontier-triage-v1',source=dict(path=str(BIN),bytes=len(b),sha256=SHA(b)),model_base=0x8000,baseline_receipt=str(BASE),baseline_receipt_sha256=SHA(BASE.read_bytes()),frontier_spec_path=str(SPEC),frontier_spec_sha256=SHA(SPEC.read_bytes()),baseline_actual_object=str(obj),baseline_actual_object_sha256=SHA(obj.read_bytes()),existing_allocations=base['allocations'],baseline_real_symbols=providers,prior_undefined_symbol_identity=spec['expected_undefined_symbols'],omitted_ROM_direct_edges=omitted,raw_decoder_sha256=SHA(DECODER.read_bytes()),r2_sha256=SHA(h.R2.read_bytes()),non_direct_UND_identities=nondirect,actual_UND_count=len(und),actual_allocation_count=len(base['allocations']),graphs=graphs,root_count=len(direct),pairwise_reachable_overlaps=pairs,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 (ROOT/'triage.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(roots=len(direct),candidates=sum(g['safe_bounded_capture_candidate']for g in graphs),graphs_with_holes=sum(bool(g['hole_bytes'])for g in graphs),existing_overlap_roots=sum(bool(g['existing_allocation_overlaps'])for g in graphs),root_shared_pairs=len(pairs),linear_extended_roots=sum(bool(g['linear_domain_extensions'])for g in graphs),unsafe=[dict(entry=g['entry'],limits=g['limits'],unsupported=g['unsupported_sites'],r2=g['r2_mismatch_sites'],linear=g['unclosed_linear_boundary'])for g in graphs if not g['safe_bounded_capture_candidate']])))

if __name__=='__main__':main()
