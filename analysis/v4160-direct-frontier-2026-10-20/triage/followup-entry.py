"""Offline bounded followup of existing opaque D810, original identity unchanged."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def main(entry=0xd810):
 t=json.loads((ROOT/'triage.json').read_text());b=Path(t['source']['path']).read_bytes();assert SHA(b)==t['source']['sha256']
 p=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';s=importlib.util.spec_from_file_location('raw',p);h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.B=b;h.P=Path(t['source']['path'])
 endimage=0x8000+len(b);limit=endimage;nodes={};todo=[(entry,'entry')];outside=[];calls=[];extensions=[];limits=[];stops=[]
 while todo:
  pc,why=todo.pop()
  if pc in nodes:continue
  known=[dict(section=name,**row)for name,row in t['existing_allocations'].items()if row['originalVA']<=pc<row['originalVA']+row['bytes']]
  if known and pc!=entry:stops.append(dict(target=pc,edge_kind=why,actual_existing_sections=known));continue
  if pc>=limit and why=='fallthrough'and pc<endimage:
   old=limit;limit=min(max(limit+4096,pc+4096),endimage);extensions.append(dict(at=pc,old_end=old,new_end=limit));todo+=outside;outside=[]
  if not entry<=pc<limit or pc&1:outside.append((pc,why));continue
  if len(nodes)>=40000:limits.append('hardbudget');break
  width,kind,edges,call=h.flow(pc);assert pc+width<=endimage
  nodes[pc]=dict(va=pc,bytes=width,raw_hex=b[pc-0x8000:pc-0x8000+width].hex(),flow=kind,successors=edges)
  if call:calls.append(dict(site=pc,**call))
  todo.extend((v,'fallthrough'if v==pc+width and kind!='direct_jump'else'explicit_control')for v in edges)
 ranges=[]
 for pc,i in sorted(nodes.items()):
  if not ranges or ranges[-1]['end_exclusive']!=pc:ranges.append(dict(start=pc,end_exclusive=pc+i['bytes']))
  else:ranges[-1]['end_exclusive']=pc+i['bytes']
 for row in ranges:row.update(bytes=row['end_exclusive']-row['start'],sha256=SHA(b[row['start']-0x8000:row['end_exclusive']-0x8000]))
 argv=[str(h.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000']
 for row in ranges:argv+=['-c','pdj '+str(sum(row['start']<=pc<row['end_exclusive']for pc in nodes))+' @ '+str(row['start'])]
 run=subprocess.run(argv+['-c','q',str(h.P)],capture_output=True,text=True,encoding='utf-8',timeout=60);assert run.returncode==0
 dis={i['addr']:i for line in run.stdout.splitlines()if line.strip()for i in json.loads(line)}
 for pc,n in nodes.items():assert dis[pc]['size']==n['bytes']and dis[pc]['bytes']==n['raw_hex']and'invalid'not in dis[pc]['opcode'];n['disassembly']=dis[pc]['opcode']
 covered={v for i in nodes.values()for v in range(i['va'],i['va']+i['bytes'])};overlaps=[]
 for name,row in t['existing_allocations'].items():
  common=covered&set(range(row['originalVA'],row['originalVA']+row['bytes']))
  if common:overlaps.append(dict(section=name,bytes=len(common)))
 union49={v for g in t['graphs']for i in g['instructions']for v in range(i['va'],i['va']+i['bytes'])}
 incoming=[dict(sourcePC=i['va'],raw_hex=i['raw_hex'])for g in t['graphs']for i in g['instructions']if (call:=h.flow(i['va'])[3])and call.get('target')==entry]
 graph=dict(entry=entry,symbol=('__tsl9v4160_address_'if entry==0x1805a else'__tsl9v4160_call_')+format(entry,'x'),entry_role=('mixed_NOTYPE_address_identity_requires_separate_captured_FUNC_helper'if entry==0x1805a else'necessary_no_link_tail_captured_FUNC_entry_fragment_only'),span=dict(start=entry,end_exclusive=max(covered)+1,bytes=max(covered)+1-entry),instructions=[nodes[pc]for pc in sorted(nodes)],reachable_ranges=ranges,reachable_bytes=len(covered),hole_bytes=max(covered)+1-entry-len(covered),calls=calls,indirect_transfer_sites=[dict(originalPC=pc,flow=n['flow'])for pc,n in nodes.items()if n['flow']in['indirect_call','indirect_tail']],outside_local_domain_edges=[dict(target=pc,edge_kind=why)for pc,why in sorted(set(outside))],stop_on_actual_existing_code=stops,limits=limits,linear_domain_extensions=extensions,r2_mismatch_sites=[],existing_allocation_overlaps=overlaps,safe_bounded_capture_candidate=not limits and not any(why=='fallthrough'for _,why in outside),full_original_function_extent_proved=False)
 result=dict(schema='ID2966-necessary-code-followup-v1',passed=graph['safe_bounded_capture_candidate'],source=t['source'],triage_sha256=SHA((ROOT/'triage.json').read_bytes()),script_sha256=SHA(Path(__file__).read_bytes()),graph=graph,actual_new_direct_incoming=incoming,overlap_original_roots_bytes=len(covered&union49),new_UND_name_not_created=True,original_NOTYPE_identity_preserved=entry==0x1805a,mixed_NOTYPE_identity_newly_established_from_direct_and_materialized_uses=entry==0x1805a,full_image_no_distance_cutoff=True,target_executed=False,emulation=False,network=False)
 (ROOT/('followup-'+format(entry,'x')+'-triage.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(passed=result['passed'],bytes=len(covered),ranges=len(ranges),overlaps=overlaps,main_overlap=result['overlap_original_roots_bytes'],stops=[dict(target=x['target'],edge_kind=x['edge_kind'])for x in stops],calls=calls,indirect=graph['indirect_transfer_sites'])))
if __name__=='__main__':main(int(sys.argv[1],16)if len(sys.argv)>1 else 0xd810)
