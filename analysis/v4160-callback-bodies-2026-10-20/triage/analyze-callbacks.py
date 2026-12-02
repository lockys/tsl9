"""Recompute body controls/PCREL, actual incoming and genuine provider contracts."""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,json,struct,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 selector=load(ROOT/'triage-callbacks.py','selector');host=load(selector.PARSER,'elf');raw=load(selector.DECODER,'raw');t=json.loads((ROOT/'triage.json').read_text());b=Path(t['source']['path']).read_bytes();assert SHA(b)==t['source']['sha256'];raw.B=b;raw.P=Path(t['source']['path']);base=json.loads(selector.BASE.read_text());spec=json.loads(selector.SPEC.read_text());assert SHA(selector.BASE.read_bytes())==t['baseline_receipt_sha256'];assert SHA(selector.SPEC.read_bytes())==t['baseline_spec_sha256'];normalplan=dict(sections=[dict(v,name=n)for n,v in base['allocations'].items()],expected_undefined_symbols={n:dict(originalVA=v)for n,v in spec['expected_undefined_symbols'].items()});e=host.ELF(Path(t['baseline_actual_object']));assert SHA(e.raw)==t['baseline_actual_object_sha256'];providers=[]
 for s in e.symbols:
  if s['binding']==1 and 0<s['index']<len(e.sections)and e.sections[s['index']]['name']in base['allocations']:
   sec=e.sections[s['index']]['name'];providers.append(dict(name=s['name'],originalVA=base['allocations'][sec]['originalVA']+s['value'],elf_type=s['type'],size=s['size'],section=sec,section_offset=s['value']))
 controls=[];pairs=[];gp=[];covered=set();nodes={};entryset={g['entry']for g in t['graphs']}
 def classify(va):
  if va in entryset:return dict(role='original_NOTYPE_callback_entry_view',name='__tsl9v4160_address_'+format(va,'x'),originalVA=va,addend=0)
  exact=[p for p in providers if p['originalVA']==va]
  if exact:
   p=sorted(exact,key=lambda p:(p['elf_type']!=2,p['name']))[0];return dict(role='actual_existing_provider',provider=p,originalVA=va,addend=0)
  contains=[p for p in providers if p['size']and p['originalVA']<va<p['originalVA']+p['size']]
  if contains:
   p=sorted(contains,key=lambda p:(p['size'],p['name']))[0];return dict(role='actual_existing_RAM_carrier_plus_offset'if p['name']=='__tsl9v4160_ram'else'actual_existing_provider_plus_offset',provider=p,originalVA=p['originalVA'],addend=va-p['originalVA'])
  if any(n['va']==va for g in t['graphs']for n in g['instructions']):return dict(role='new_local_instruction_label',originalVA=va,addend=0)
  return dict(role='unprovided_target_no_type_or_extent_inferred',originalVA=va)
 for g in t['graphs']:
  assert g['safe_bounded_capture_candidate']and not any(g[k]for k in ['hole_bytes','known_code_stop_edges','outside_image_edges','limits','r2_mismatch_sites','instruction_overlap_sites','indirect_transfer_sites'])
  seen={n['va']:n for n in g['instructions']};calls=[]
  for pc,n in seen.items():
   width,flow,edges,call=raw.flow(pc);assert(width,flow,edges)==(n['bytes'],n['flow'],n['successors']);assert n['raw_hex']==b[pc-0x8000:pc-0x8000+width].hex()and n['disassembly'];assert all(target in seen for target in edges);region=set(range(pc,pc+width));assert not region&covered;covered|=region;nodes[pc]=n
   if call:calls.append(dict(site=pc,**call));controls.append(dict(originalPC=pc,kind='direct_call',target=call['target'],resolution=classify(call['target'])))
   elif flow in['direct_jump','conditional_branch']:target=edges[0];controls.append(dict(originalPC=pc,kind=flow,target=target,resolution=classify(target)))
   value=int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
   if width==4 and value&127==0x17:
    low=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert low&127 in[3,0x13,0x23]and(low>>15)&31==(value>>7)&31;imm=(((low>>25)<<5)|((low>>7)&31))if low&127==0x23 else low>>20;target=(pc+host.SX(value&0xfffff000,32)+host.SX(imm,12))&0xffffffff;pairs.append(dict(highPC=pc,lowPC=pc+4,target=target,low_type='S'if low&127==0x23 else'I',high_raw_hex=n['raw_hex'],low_raw_hex=b[pc+4-0x8000:pc+8-0x8000].hex(),resolution=classify(target)))
   if width==4 and value&127 in[3,0x13,0x23]and(value>>15)&31==3:
    imm=(((value>>25)<<5)|((value>>7)&31))if value&127==0x23 else value>>20;gp.append(dict(originalPC=pc,numeric_address=0x20004000+host.SX(imm,12),runtime_value_unknown=True))
  assert sorted(calls,key=lambda x:x['site'])==sorted(g['calls'],key=lambda x:x['site'])
 assert len(covered)==352 and len(nodes)==115 and len(pairs)==16 and len(controls)==12 and sum(x['resolution']['role']=='actual_existing_RAM_carrier_plus_offset'for x in pairs)==14 and sum(x['resolution']['role']=='original_NOTYPE_callback_entry_view'for x in pairs)==2
 assert not any(covered&set(range(v['originalVA'],v['originalVA']+v['bytes']))for v in base['allocations'].values())
 incoming_modes={};canonical=None
 for mode in ['c','cpp']:
  obj=Path(base['modes'][mode]['integrated_object']);assert SHA(obj.read_bytes())==base['modes'][mode]['integrated_sha256'];elf=host.ELF(obj);assert len(elf.relocs)==6258;norm=[];hits=[]
  for r in elf.relocs:
   target=host.normalized(elf,r,normalplan);norm.append((r['section'],r['offset'],r['type'],target))
   if target in covered:hits.append(dict(sourcePC=base['allocations'][r['section']]['originalVA']+r['offset'],section=r['section'],offset=r['offset'],type=r['type'],symbol=r['symbol']['name'],symbol_type=r['symbol']['type'],symbol_shndx=r['symbol']['index'],addend=r['addend'],normalized_target=target))
  assert {(x['sourcePC'],x['normalized_target'],x['type'])for x in hits}=={(0xf68c,0xf4d0,23),(0xf6be,0xf4d0,23),(0xf6f0,0xf578,23),(0xf722,0xf578,23)}and len(hits)==4
  if canonical is None:canonical=Counter(norm)
  else:assert canonical==Counter(norm)
  incoming_modes[mode]=dict(object=str(obj),object_sha256=SHA(obj.read_bytes()),all6258_RELA_types_scanned=sorted({r['type']for r in elf.relocs}),all_incoming_to_body_ranges=hits)
 required=[]
 for va in [0x82a8,0x9124,0xf1c2]:
  p=next(p for p in providers if p['originalVA']==va and p['elf_type']==2);sec=base['allocations'][p['section']];a=e.names[p['section']];assert a['data']==b[va-0x8000:va-0x8000+sec['bytes']]and SHA(a['data'])==sec['sha256']and p['section_offset']==0 and p['size']==sec['bytes']and a['flags']==6
  required.append(dict(section=p['section'],name=p['name'],originalVA=va,bytes=sec['bytes'],sha256=sec['sha256'],real_provider=p['name'],provider_elf_type=2,provider_size=p['size'],provider_section_value=0,baseline_receipt=t['baseline_receipt'],baseline_receipt_sha256=t['baseline_receipt_sha256'],baseline_actual_object=t['baseline_actual_object'],baseline_actual_object_sha256=t['baseline_actual_object_sha256'],existing_RELA_count=sum(r['section']==p['section']for r in e.relocs),new_module_must_not_reemit_existing_RELA=True,new_to_old_control_edges=[dict(sourcePC=x['originalPC'],source_width=nodes[x['originalPC']]['bytes'],raw_hex=nodes[x['originalPC']]['raw_hex'],targetPC=va,is_fallthrough=False)for x in controls if x['target']==va]))
 unknown=[x for x in controls+pairs if x['resolution']['role']=='unprovided_target_no_type_or_extent_inferred'];assert not unknown
 result=dict(schema='ID2966-callback-body-relations-validation-v1',passed=True,source=t['source'],triage_sha256=SHA((ROOT/'triage.json').read_bytes()),baseline_receipt_sha256=t['baseline_receipt_sha256'],root_count=2,new_code_bytes=352,new_fragments=2,instructions=115,normal_PCREL_pairs=16,LOW_format_counts=dict(Counter(x['low_type']for x in pairs)),controls=controls,PCREL_pairs=pairs,GP_relative_sites=gp,baseline_real_symbols=providers,required_existing_code_storage=required,all_incoming_actual_modes=incoming_modes,C_CPP_normalized_RELA_multisets_equal=True,new_unknown_direct_or_materialized_dependencies=unknown,new_indirect_sites=[],new_finite_or_literal_candidates=[],shared_or_old_overlap_bytes=0,holes=0,new_code_views_required=[],fixed_layout_fallthrough_contracts=[],expected_standalone_external_names=['__tsl9v4160_call_82a8','__tsl9v4160_call_9124','__tsl9v4160_call_f1c2','__tsl9v4160_ram'],original_NOTYPE_identities_preserved=True,source_C_ABI_or_hardware_proved=False,source_files={n:SHA((ROOT/n).read_bytes())for n in ['triage-callbacks.py','analyze-callbacks.py','triage.json']},network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 (ROOT/'relationships.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ['passed','new_code_bytes','new_fragments','instructions','normal_PCREL_pairs','LOW_format_counts','new_unknown_direct_or_materialized_dependencies']}))
if __name__=='__main__':main()
