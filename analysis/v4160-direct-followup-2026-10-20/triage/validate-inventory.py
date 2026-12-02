"""Reopen actual ELF/raw graphs; retain old/shared storage instead of copying it."""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 t=json.loads((ROOT/'triage.json').read_text());r=json.loads((ROOT/'relationships.json').read_text());f=json.loads((ROOT/'followup-d810-triage.json').read_text());b=Path(t['source']['path']).read_bytes();selector=load(ROOT/'triage-next.py','selector');raw=load(selector.DECODER,'raw');raw.P=selector.BIN;raw.B=b
 assert SHA(b)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert SHA((ROOT/'triage.json').read_bytes())==r['triage_sha256']==f['triage_sha256']
 base=json.loads(selector.BASE.read_text());spec=json.loads(selector.SPEC.read_text());assert SHA(selector.BASE.read_bytes())==t['baseline_receipt_sha256']==selector.EXPECTED['receipt_sha256'];assert SHA(selector.SPEC.read_bytes())==t['frontier_spec_sha256']==base['source_files']['evidence\\direct-successors-integration.json']
 obj=Path(t['baseline_actual_object']);assert SHA(obj.read_bytes())==selector.EXPECTED['object_sha256']==t['baseline_actual_object_sha256'];elf=load(selector.ELFPARSER,'elf').ELF(obj);assert len(elf.relocs)==4636 and len(base['allocations'])==392
 actual={};ROM=[]
 for rel in elf.relocs:
  if rel['type']not in[16,17,44,45]or rel['symbol']['index']!=0:continue
  name=rel['symbol']['name'];pc=base['allocations'][rel['section']]['originalVA']+rel['offset'];target=spec['expected_undefined_symbols'][name]+rel['addend'];assert selector.encoded_control(b,pc,rel['type'])==target
  if name=='__tsl9v4160_rom_entry':ROM.append(pc);continue
  actual.setdefault(name,[]).append((pc,target))
 assert len(actual)==49==t['root_count']==r['root_count'];assert set(actual)=={g['symbol']for g in t['graphs']}
 union=set();nodes={};unknown=set();total=0
 for g in t['graphs']+[f['graph']]:
  assert g['safe_bounded_capture_candidate']and not any(g.get(k)for k in['limits','unsupported_sites','instruction_overlap_sites','r2_mismatch_sites','unclosed_linear_boundary','linear_domain_extensions'])
  if g['symbol']in actual:assert sorted(actual[g['symbol']])==sorted((x['originalPC'],x['target'])for x in g['incoming_actual_ELF_relocations'])
  seen={n['va']:n for n in g['instructions']};covered=set();outside=set();calls=[]
  for pc,n in seen.items():
   width,flow,edges,call=raw.flow(pc);assert(width,flow,edges)==(n['bytes'],n['flow'],n['successors']);assert n['raw_hex']==b[pc-0x8000:pc-0x8000+width].hex()and n['disassembly']
   if call:calls.append(dict(site=pc,**call))
   for target in edges:
    why='fallthrough'if target==pc+width and flow!='direct_jump'else'explicit_control'
    if g['entry']<=target<g['entry']+4096 and not target&1:assert target in seen
    else:outside.add((target,why))
   covered.update(range(pc,pc+width))
   if pc in nodes:assert nodes[pc]['raw_hex']==n['raw_hex']
   nodes[pc]=n
   if flow in['indirect_call','indirect_tail']:unknown.add(pc)
  assert outside=={(x['target'],x['edge_kind'])for x in g['outside_local_domain_edges']}and not any(why=='fallthrough'for _,why in outside)
  assert sorted(calls,key=lambda x:x['site'])==sorted(g['calls'],key=lambda x:x['site']);assert len(covered)==g['reachable_bytes']
  for x in g['reachable_ranges']:assert SHA(b[x['start']-0x8000:x['end_exclusive']-0x8000])==x['sha256']
  if g['entry']!=0xd810:union|=covered;total+=len(covered)
 oldbytes={v for x in base['allocations'].values()for v in range(x['originalVA'],x['originalVA']+x['bytes'])};assert len(union)==3616 and total==3706 and len(union&oldbytes)==112
 proposed=set()
 for x in r['proposed_physical_fragments']:
  region=set(range(x['start'],x['end_exclusive']));assert not proposed&region;proposed|=region;assert SHA(b[x['start']-0x8000:x['end_exclusive']-0x8000])==x['sha256']
 assert proposed==union-oldbytes and len(proposed)==3504 and len(r['proposed_physical_fragments'])==50
 assert sorted(x['shared_bytes']for x in t['pairwise_reachable_overlaps'])==[30,60]and not any(x['instruction_boundary_conflict']for x in t['pairwise_reachable_overlaps'])
 assert len(r['AUIPC_inventory'])==77 and not any('status'in x for x in r['AUIPC_inventory'])
 controls=r['nonzero_direct_control_references'];assert len(controls)==5 and all(0xad48<=x['originalPC']<0xadb8 and x['resolution']['provider']['name']=='__tsl9v4160_call_ad48'for x in controls)
 assert len(r['all_nonzero_provider_offset_references'])==60 and sum(x['resolution']['provider']['name']=='__tsl9v4160_ram'for x in r['all_nonzero_provider_offset_references'])==55
 assert unknown=={0x9506,0x137e6,0x13926,0x139e8,0x1564e,0x1733c}
 assert f['passed']and f['graph']['reachable_bytes']==88 and not f['graph']['hole_bytes']and f['overlap_original49_bytes']==0 and not f['graph']['existing_allocation_overlaps']
 assert f['actual_new_direct_incoming']==[dict(sourcePC=0xded0,raw_hex='eff01f94')]
 oldname='.text.tsl9v4160.direct_successors_ad48';old=base['allocations'][oldname];assert old['bytes']==112 and old['originalVA']==0xad48 and old['sha256']==SHA(b[0xad48-0x8000:0xadb8-0x8000])
 actualsection=next(x for x in elf.sections if x['name']==oldname);assert actualsection['size']==112 and actualsection['flags']==6
 provider=next(s for s in elf.symbols if s['name']=='__tsl9v4160_call_ad48');assert provider['type']==2 and provider['binding']==1 and provider['size']==112 and provider['value']==0 and provider['index']==actualsection['index']
 crossing=[]
 for pc,n in nodes.items():
  if pc not in proposed:continue
  for target in n['successors']:
   if 0xad48<=target<0xadb8:crossing.append(dict(sourcePC=pc,source_width=n['bytes'],raw_hex=n['raw_hex'],targetPC=target,is_fallthrough=target==pc+n['bytes']and n['flow']!='direct_jump'))
 assert crossing==[dict(sourcePC=0xadd2,source_width=2,raw_hex='9dbf',targetPC=0xad48,is_fallthrough=False)]
 required=dict(section=oldname,name=provider['name'],originalVA=old['originalVA'],bytes=112,sha256=old['sha256'],real_provider=provider['name'],provider_elf_type=2,provider_size=112,provider_section_value=0,baseline_receipt=str(selector.BASE),baseline_receipt_sha256=SHA(selector.BASE.read_bytes()),baseline_actual_object=str(obj),baseline_actual_object_sha256=SHA(obj.read_bytes()),existing_RELA_count=sum(x['section']==oldname for x in elf.relocs),new_module_must_not_reemit_existing_RELA=True,new_to_old_control_edges=crossing)
 assert required['existing_RELA_count']==26
 result=dict(schema='ID2966-direct49-followup-inventory-validation-v1',passed=True,source_files={name:SHA((ROOT/name).read_bytes())for name in['triage-next.py','analyze-relationships.py','followup-d810.py','validate-inventory.py','triage.json','relationships.json','followup-d810-triage.json']},actual_direct_roots=49,incoming_actual_direct_RELA=sum(map(len,actual.values())),ROM_sites=len(ROM),new49bytes=3504,new49fragments=50,old_reused_bytes=112,root_shared_duplicate_bytes=90,normal_AUIPC_pairs=77,RAM_provider_offset_sites=55,old_source_control_offset_sites=5,remaining_indirect_sites=sorted(unknown),followup_D810_bytes=88,required_existing_code_storage=[required],fixed_layout_fallthrough_contracts=[],cross_module_fallthrough_claim_false=True,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 followups=[]
 for va,size in [(0x954e,110),(0x95bc,82),(0xfe08,20)]:
  fp=ROOT/('followup-'+format(va,'x')+'-triage.json');row=json.loads(fp.read_text());assert row['passed']and row['graph']['entry']==va and row['graph']['reachable_bytes']==size and not row['graph']['existing_allocation_overlaps']and row['overlap_original49_bytes']==0 and not row['graph']['hole_bytes']and not row['graph']['indirect_transfer_sites']
  for n in row['graph']['instructions']:
   width,flow,edges,call=raw.flow(n['va']);assert(width,flow,edges)==(n['bytes'],n['flow'],n['successors']);assert n['raw_hex']==b[n['va']-0x8000:n['va']-0x8000+width].hex()
  followups.append(dict(originalVA=va,bytes=size,path=str(fp),sha256=SHA(fp.read_bytes())))
 result['other_necessary_opaque_followups']=followups;result['source_files'].update({x.name:SHA(x.read_bytes())for x in [ROOT/'followup-opaque.py']+[Path(x['path'])for x in followups]})
 (ROOT/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in['passed','actual_direct_roots','new49bytes','new49fragments','old_reused_bytes','followup_D810_bytes']}))
if __name__=='__main__':main()
