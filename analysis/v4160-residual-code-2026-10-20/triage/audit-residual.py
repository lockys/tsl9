"""Host-only residual selector/incoming/CFG/operand audit; no native generation."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 tr=json.loads((ROOT/'triage.json').read_text());rel=json.loads((ROOT/'relationships.json').read_text());selector=load(ROOT/'triage-next.py','selector');host=load(selector.ELFPARSER,'elf');raw=load(selector.DECODER,'raw');b=Path(tr['source']['path']).read_bytes();raw.B=b;raw.P=Path(tr['source']['path'])
 assert SHA(b)==tr['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';assert SHA((ROOT/'triage.json').read_bytes())==rel['triage_sha256'];assert SHA(selector.BASE.read_bytes())==tr['baseline_receipt_sha256']=='2001fc4b15274f6ce8b7c4ae9c21ab7e18f5010dc70f3a9cfc3ae2abc1e3063c'
 base=json.loads(selector.BASE.read_text());spec=json.loads(selector.SPEC.read_text());assert SHA(selector.SPEC.read_bytes())==tr['frontier_spec_sha256']==base['source_files']['evidence\\direct-frontier-integration.json'];assert len(base['allocations'])==545 and len(spec['expected_undefined_symbols'])==65
 normalized_plan=dict(sections=[dict(row,name=name)for name,row in base['allocations'].items()],expected_undefined_symbols={n:dict(originalVA=v)for n,v in spec['expected_undefined_symbols'].items()});modes={};canonical=None
 for mode in ['c','cpp']:
  obj=Path(base['modes'][mode]['integrated_object']);assert SHA(obj.read_bytes())==base['modes'][mode]['integrated_sha256'];elf=host.ELF(obj);assert len(elf.relocs)==6256
  direct={};incoming=[];ROM=[];all_normalized=[]
  for row in elf.relocs:
   target=host.normalized(elf,row,normalized_plan);pc=base['allocations'][row['section']]['originalVA']+row['offset'];item=dict(sourcePC=pc,source_section=row['section'],offset=row['offset'],type=row['type'],symbol=row['symbol']['name'],symbol_type=row['symbol']['type'],symbol_shndx=row['symbol']['index'],addend=row['addend'],normalized_S_plus_A=target)
   all_normalized.append((row['section'],row['offset'],row['type'],target))
   if any(g['entry']<=target<g['entry']+g['reachable_bytes']for g in tr['graphs']):incoming.append(item)
   if row['type']in[16,17,44,45]and row['symbol']['index']==0:
    assert selector.encoded_control(b,pc,row['type'])==target
    if row['symbol']['name']=='__tsl9v4160_rom_entry':ROM.append(item)
    else:direct.setdefault(row['symbol']['name'],[]).append(item)
  assert set(direct)=={'__tsl9v4160_call_9ae4','__tsl9v4160_call_f666'}and len(incoming)==2
  assert {(x['sourcePC'],x['normalized_S_plus_A'],x['type'])for x in incoming}=={(0x1557e,0x9ae4,17),(0xb192,0xf666,17)}
  if canonical is None:canonical=sorted(all_normalized)
  else:assert canonical==sorted(all_normalized)
  modes[mode]=dict(object=str(obj),object_sha256=SHA(obj.read_bytes()),actual_RELA_count=len(elf.relocs),all_incoming_to_entry_and_body_ranges=incoming,all_incoming_types_scanned=sorted({x['type']for x in elf.relocs}),actual_type_set=sorted({x['type']for x in elf.relocs}),actual_direct_UND_count_including_ROM=3,ROM_direct_sites=ROM)
 covered=set();instruction_count=0
 for graph in tr['graphs']:
  assert graph['entry']in[0x9ae4,0xf666]and graph['reachable_bytes']==12 and graph['safe_bounded_capture_candidate'];assert not any(graph[k]for k in['hole_bytes','outside_local_domain_edges','calls','indirect_transfer_sites','existing_allocation_overlaps','limits','unsupported_sites','r2_mismatch_sites','unclosed_linear_boundary','linear_domain_extensions'])
  nodes={x['va']:x for x in graph['instructions']};assert len(nodes)==4
  for pc,n in nodes.items():
   width,flow,edges,call=raw.flow(pc);assert(width,flow,edges)==(n['bytes'],n['flow'],n['successors'])and call is None;assert n['raw_hex']==b[pc-0x8000:pc-0x8000+width].hex()and n['disassembly'];assert all(target in nodes for target in edges);region=set(range(pc,pc+width));assert not region&covered;covered|=region;instruction_count+=1
  assert nodes[max(nodes)]['flow']=='return'
  for run in graph['reachable_ranges']:assert SHA(b[run['start']-0x8000:run['end_exclusive']-0x8000])==run['sha256']
 assert len(covered)==24 and instruction_count==8 and not tr['pairwise_reachable_overlaps']and rel['proposed_unique_new_bytes']==24 and len(rel['proposed_physical_fragments'])==2
 for old in base['allocations'].values():assert not covered&set(range(old['originalVA'],old['originalVA']+old['bytes']))
 assert len(rel['AUIPC_inventory'])==1 and rel['AUIPC_inventory'][0]['low_type']=='S'and rel['AUIPC_inventory'][0]['target']==0x2000bf99 and not rel['unprovided_reference_targets']
 hi=struct.unpack_from('<I',b,0xf668-0x8000)[0];lo=struct.unpack_from('<I',b,0xf66c-0x8000)[0];immediate=host.SX(((lo>>25)<<5)|((lo>>7)&31),12);assert hi&127==0x17 and(hi>>7)&31==14 and lo&127==0x23 and(lo>>12)&7==0 and(lo>>15)&31==14 and(lo>>20)&31==15;assert (0xf668+host.SX(hi&0xfffff000,32)+immediate)&0xffffffff==0x2000bf99
 lui=struct.unpack_from('<I',b,0x9ae4-0x8000)[0];sw=struct.unpack_from('<I',b,0x9aea-0x8000)[0];assert lui&127==0x37 and(lui>>7)&31==15 and sw&127==0x23 and(sw>>12)&7==2 and(sw>>15)&31==15 and(sw>>20)&31==14;storeaddr=((lui&0xfffff000)+host.SX(((sw>>25)<<5)|((sw>>7)&31),12))&0xffffffff;assert storeaddr==0x40010814
 li_a4=struct.unpack_from('<H',b,0x9ae8-0x8000)[0];li_a5=struct.unpack_from('<H',b,0xf666-0x8000)[0]
 assert li_a4&3==li_a5&3==1 and li_a4>>13==li_a5>>13==2 and(li_a4>>7)&31==14 and(li_a5>>7)&31==15
 assert host.SX(((li_a4>>12)&1)<<5|((li_a4>>2)&31),6)==2 and host.SX(((li_a5>>12)&1)<<5|((li_a5>>2)&31),6)==1
 result=dict(schema='ID2966-residual2-actual-incoming-and-CFG-audit-v1',passed=True,source_firmware_sha256=SHA(b),baseline_receipt_sha256=SHA(selector.BASE.read_bytes()),baseline_spec_sha256=SHA(selector.SPEC.read_bytes()),modes=modes,C_CPP_normalized_relocation_multisets_equal=True,selected_roots=[0x9ae4,0xf666],new_code_bytes=24,new_physical_fragments=2,instructions=8,shared_bytes=0,overlap_old545_bytes=0,holes=0,normal_AUIPC_pairs=1,PCREL_LOW_format='S',new_direct_calls=0,new_control_tails=0,new_indirect_sites=0,new_literal_or_finite_table_candidates=0,expected_standalone_body_control_relocations=0,expected_standalone_body_PCREL_relocations=2,static_decoded_store_operands=[dict(sourcePC=0x9aea,numeric_address=0x40010814,width=4,constant_value=2,peripheral_identity_or_runtime_effect_proved=False),dict(sourcePC=0xf66c,numeric_address=0x2000bf99,width=1,constant_value=1,existing_RAM_provider='__tsl9v4160_ram',provider_originalVA=0x20004000,semantic_addend=0x7f99,runtime_value_or_physical_RAM_proved=False)],conditional_future_direct_frontier=dict(if_two_true_bodies_are_implemented_and_integrated_without_new_obligations=True,resident_ROM_is_only_remaining_direct_UND=True,materialized_only_UND_count=62,full_firmware_or_ABI_closure=False),source_files={p.name:SHA(p.read_bytes())for p in ROOT.iterdir()if p.is_file()and p.name in ['triage-next.py','analyze-relationships.py','audit-residual.py','triage.json','relationships.json']},native_source_generated=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 (ROOT/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in['passed','new_code_bytes','new_physical_fragments','instructions','new_direct_calls','new_indirect_sites','normal_AUIPC_pairs']}))
if __name__=='__main__':main()
