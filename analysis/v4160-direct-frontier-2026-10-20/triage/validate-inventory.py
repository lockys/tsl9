"""Actual84 direct selector and all raw CFG bytes/edges rechecked offline."""
from pathlib import Path
import hashlib,importlib.util,json,sys,struct
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 selector=load(ROOT/'triage-next.py','selector');raw=load(selector.DECODER,'raw');host=load(selector.ELFPARSER,'elf');t=json.loads((ROOT/'triage.json').read_text());r=json.loads((ROOT/'relationships.json').read_text());b=Path(t['source']['path']).read_bytes();raw.B=b;raw.P=Path(t['source']['path'])
 assert SHA(b)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 assert SHA((ROOT/'triage.json').read_bytes())==r['triage_sha256'];assert SHA(selector.BASE.read_bytes())==t['baseline_receipt_sha256']==selector.EXPECTED['receipt_sha256']
 base=json.loads(selector.BASE.read_text());spec=json.loads(selector.SPEC.read_text());assert SHA(selector.SPEC.read_bytes())==t['frontier_spec_sha256']==base['source_files']['evidence\\direct-followup-integration.json']
 obj=Path(t['baseline_actual_object']);assert SHA(obj.read_bytes())==t['baseline_actual_object_sha256']==selector.EXPECTED['object_sha256'];elf=host.ELF(obj);assert len(elf.relocs)==5765 and len(base['allocations'])==453
 actual={};ROM=[]
 for row in elf.relocs:
  if row['type']not in[16,17,44,45]or row['symbol']['index']!=0:continue
  name=row['symbol']['name'];pc=base['allocations'][row['section']]['originalVA']+row['offset'];target=spec['expected_undefined_symbols'][name]+row['addend'];assert selector.encoded_control(b,pc,row['type'])==target
  if name=='__tsl9v4160_rom_entry':ROM.append(pc);continue
  actual.setdefault(name,[]).append((pc,target))
 assert len(actual)==t['root_count']==r['root_count']==84 and sum(map(len,actual.values()))==143
 assert set(actual)=={g['symbol']for g in t['graphs']};assert {g['symbol']for g in t['graphs']if g['symbol'].startswith('__tsl9v4160_address_')}=={'__tsl9v4160_address_1552a','__tsl9v4160_address_edf2'}
 allnodes={};union=set();out=[];unknown=set()
 def verify_graph(g,followup=False):
  assert g['safe_bounded_capture_candidate']and not any(g.get(k)for k in ['limits','unsupported_sites','instruction_overlap_sites','r2_mismatch_sites','unclosed_linear_boundary','linear_domain_extensions'])
  seen={i['va']:i for i in g['instructions']};covered=set();calls=[];outside=set();stops=g.get('stop_on_actual_existing_code',[])
  for pc,n in seen.items():
   width,flow,edges,call=raw.flow(pc);assert (width,flow,edges)==(n['bytes'],n['flow'],n['successors'])and n['raw_hex']==b[pc-0x8000:pc-0x8000+width].hex()and n['disassembly']
   if call:calls.append(dict(site=pc,**call))
   for target in edges:
    why='fallthrough'if target==pc+width and flow!='direct_jump'else('conditional_control'if flow=='conditional_branch'else'explicit_control')
    if target not in seen:
     stop=next((x for x in stops if x['target']==target),None)
     if stop:assert any(v['originalVA']<=target<v['originalVA']+v['bytes']for v in base['allocations'].values())
     else:assert flow=='direct_jump';outside.add((target,'explicit_control'));out.append(dict(root=g['entry'],sourcePC=pc,target=target,raw_hex=n['raw_hex']))
   if pc in allnodes:assert allnodes[pc]['raw_hex']==n['raw_hex']
   allnodes[pc]=n;covered.update(range(pc,pc+width))
   if flow in['indirect_call','indirect_tail']:unknown.add(pc)
  assert sorted(calls,key=lambda x:x['site'])==sorted(g['calls'],key=lambda x:x['site'])and len(covered)==g['reachable_bytes']
  assert outside=={(x['target'],x['edge_kind'])for x in g['outside_local_domain_edges']}
  for row in g['reachable_ranges']:assert SHA(b[row['start']-0x8000:row['end_exclusive']-0x8000])==row['sha256']
  assert len(covered)==sum(n['bytes']for n in seen.values());assert not any(covered&set(range(x['originalVA'],x['originalVA']+x['bytes']))for x in base['allocations'].values())
  return covered
 for g in t['graphs']:
  assert sorted(actual[g['symbol']])==sorted((x['originalPC'],x['target'])for x in g['incoming_actual_ELF_relocations']);covered=verify_graph(g);assert not union&covered;union|=covered
 assert len(union)==2992 and len(allnodes)==1002 and not t['pairwise_reachable_overlaps']
 proposed=set()
 for row in r['proposed_physical_fragments']:
  region=set(range(row['start'],row['end_exclusive']));assert not region&proposed;proposed|=region;assert SHA(b[row['start']-0x8000:row['end_exclusive']-0x8000])==row['sha256']
 assert proposed==union and len(r['proposed_physical_fragments'])==84 and not r['hole_inventory']
 assert len(r['AUIPC_inventory'])==119 and not any('status'in x for x in r['AUIPC_inventory'])
 for pair in r['AUIPC_inventory']:
  pc=pair['originalPC'];hi,lo=struct.unpack_from('<II',b,pc-0x8000);imm=(((lo>>25)<<5)|((lo>>7)&31))if lo&127==0x23 else lo>>20;assert (pc+host.SX(hi&0xfffff000,32)+host.SX(imm,12))&0xffffffff==pair['target']
 assert len(r['all_nonzero_provider_offset_references'])==102 and all(x['resolution']['provider']['name']=='__tsl9v4160_ram'for x in r['all_nonzero_provider_offset_references'])and not r['nonzero_direct_control_references']
 followups=[];followbytes=set()
 for va,size in [(0x10022,16),(0xf47e,82),(0xf9a4,72),(0x1805a,94)]:
  path=ROOT/('followup-'+format(va,'x')+'-triage.json');f=json.loads(path.read_text());assert f['passed']and f['triage_sha256']==SHA((ROOT/'triage.json').read_bytes());covered=verify_graph(f['graph'],True);assert len(covered)==size and not covered&union and not covered&followbytes;followbytes|=covered
  followups.append(dict(originalVA=va,bytes=size,path=str(path),sha256=SHA(path.read_bytes()),symbol=f['graph']['symbol'],holes=f['graph']['hole_bytes'],required_existing_stop_edges=f['graph'].get('stop_on_actual_existing_code',[])))
 assert len(followbytes)==264
 unknown_tails=[]
 for row in out:
  target=row['target'];known=[x for x in t['baseline_real_symbols']if x['originalVA']==target];local=target in allnodes
  if not known and not local:unknown_tails.append(row)
 assert not unknown_tails
 oldsection='.text.tsl9v4160.direct_expansion_13d48';old=base['allocations'][oldsection];a=elf.names[oldsection];sym=elf.symbol['__tsl9v4160_call_13d48'];assert a['size']==old['bytes']==140 and a['data']==b[0x13d48-0x8000:0x13dd4-0x8000]and SHA(a['data'])==old['sha256']and a['flags']==6;assert sym['binding']==1 and sym['type']==2 and sym['size']==140 and sym['value']==0 and elf.sections[sym['index']]['name']==oldsection
 required=dict(section=oldsection,name=sym['name'],originalVA=0x13d48,bytes=140,sha256=old['sha256'],real_provider=sym['name'],provider_elf_type=2,provider_size=140,provider_section_value=0,baseline_receipt=str(selector.BASE),baseline_receipt_sha256=t['baseline_receipt_sha256'],baseline_actual_object=str(obj),baseline_actual_object_sha256=t['baseline_actual_object_sha256'],existing_RELA_count=sum(x['section']==oldsection for x in elf.relocs),new_module_must_not_reemit_existing_RELA=True,new_to_old_control_edges=[dict(sourcePC=n['va'],source_width=n['bytes'],raw_hex=n['raw_hex'],targetPC=0x13d48,is_fallthrough=False)for n in allnodes.values()if n['flow']=='direct_jump'and 0x13d48 in n['successors']])
 result=dict(schema='ID2966-actual84-frontier-inventory-validation-v1',passed=True,actual_direct_roots=84,actual_incoming_direct_RELA=143,ROM_sites=len(ROM),actual_baseline_allocations=453,actual_baseline_RELA=5765,new84bytes=2992,new84fragments=84,main_instructions=1002,old_reused_bytes=0,main_shared_bytes=0,normal_AUIPC_pairs=119,RAM_provider_offset_sites=102,control_nonzero_addend_sites=0,no_arbitrary_distance_cutoff=True,all_main_outward_no_link_edges_resolve_to_true_existing_or_necessary_followup_code=True,main_indirect_sites=[0x8e86],all_pre_finite_indirect_sites=sorted(unknown),necessary_followups=followups,pre_finite_total_new_code=3256,required_existing_code_storage=[required],fixed_layout_fallthrough_contracts=[],native_provider_generated=False,source_files={p.name:SHA(p.read_bytes())for p in ROOT.iterdir()if p.is_file()and(p.suffix=='.py'or p.name in ['triage.json','relationships.json']or p.name.startswith('followup-'))},network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 (ROOT/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ['passed','actual_direct_roots','new84bytes','new84fragments','pre_finite_total_new_code','all_pre_finite_indirect_sites']}))
if __name__=='__main__':main()
