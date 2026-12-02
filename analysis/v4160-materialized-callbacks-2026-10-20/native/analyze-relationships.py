"""Independent raw relationship, provider/storage and anchor-impact ledger."""
from pathlib import Path
import collections,hashlib,importlib.util,json,runpy,struct,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';SHA=lambda b:hashlib.sha256(b).hexdigest()
def main():
 t=json.loads((HERE/'body-triage.json').read_text());raw=Path(t['source']['path']).read_bytes();assert SHA(raw)==t['source']['sha256'];base=json.loads(Path(t['baseline_receipt']).read_text());assert SHA(Path(t['baseline_receipt']).read_bytes())==t['baseline_receipt_sha256'];host=runpy.run_path(str(PROJECT/'verify.py'));ELF=host['ELF'];dep=runpy.run_path(str(PROJECT/'verify-dependencies.py'));direct=dep['direct_target'];e=ELF(Path(t['baseline_actual_object']));assert SHA(e.raw)==t['baseline_actual_object_sha256'];alloc=base['allocations'];providers=t['baseline_real_symbols'];instructions={i['va']:i for i in t['instructions']};entryset={x['originalVA']for x in t['all_entry_symbols']};covered=set();controls=[];pairs=[];gp=[];special=[]
 def classify(va):
  if va in entryset:return dict(role='new_original_NOTYPE_entry_code_view',name=next(x['name']for x in t['all_entry_symbols']if x['originalVA']==va),originalVA=va,addend=0)
  if va in instructions:return dict(role='new_local_instruction_label',originalVA=va,addend=0)
  exact=[p for p in providers if p['originalVA']==va]
  if exact:
   p=sorted(exact,key=lambda p:(p['elf_type']!=2,p['name']))[0];return dict(role='existing_actual_provider',provider=p,originalVA=va,addend=0)
  containing=[p for p in providers if p['size']and p['originalVA']<va<p['originalVA']+p['size']]
  if containing:
   p=sorted(containing,key=lambda p:(p['size'],p['name']))[0];return dict(role='existing_actual_RAM_carrier_plus_offset'if p['name']=='__tsl9v4160_ram'else'existing_actual_provider_plus_offset',provider=p,originalVA=p['originalVA'],addend=va-p['originalVA'])
  prior=[n for n,x in t['prior_undefined_symbol_identity'].items()if x==va]
  if prior:return dict(role='prior_true_UND_identity_no_provider_or_extent',name=sorted(prior)[0],originalVA=va,addend=0)
  old=[dict(s,name=n)for n,s in alloc.items()if s['originalVA']<=va<s['originalVA']+s['bytes']]
  if old:return dict(role='existing_storage_needs_instruction_boundary_view',storage=old[0],originalVA=va)
  return dict(role='new_true_UND_no_provider_or_extent',originalVA=va)
 for pc,i in sorted(instructions.items()):
  bits=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');width=i['bytes'];assert raw[pc-0x8000:pc-0x8000+width].hex()==i['raw_hex'];area=set(range(pc,pc+width));assert not area&covered;covered|=area;target=direct(pc,width,bits)
  if target:controls.append(dict(originalPC=pc,type_number=target[0],target=target[1],resolution=classify(target[1])))
  if width==4 and bits&127==0x17:
   low=struct.unpack_from('<I',raw,pc+4-0x8000)[0];assert pc+4 in instructions and low&127 in(3,0x13,0x23)and low>>15&31==bits>>7&31;op=low&127;imm=((low>>25<<5)|(low>>7&31))if op==0x23 else low>>20;sx=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x;va=(pc+sx(bits&0xfffff000,32)+sx(imm,12))&0xffffffff;pairs.append(dict(highPC=pc,lowPC=pc+4,target=va,low_type='S'if op==0x23 else'I',high_raw_hex=i['raw_hex'],low_raw_hex=instructions[pc+4]['raw_hex'],resolution=classify(va)))
  if width==4 and bits&127 in(3,0x13,0x23)and bits>>15&31==3:
   op=bits&127;imm=((bits>>25<<5)|(bits>>7&31))if op==0x23 else bits>>20;imm=imm-4096 if imm&2048 else imm;gp.append(dict(originalPC=pc,numeric_address=0x20004000+imm,runtime_value_unknown=True))
 assert len(covered)==t['total_unique_new_bytes'];assert not any(covered&set(range(s['originalVA'],s['originalVA']+s['bytes']))for s in alloc.values());incoming={}
 for mode in('c','cpp'):
  obj=Path(base['modes'][mode]['integrated_object']);elf=ELF(obj);w=ELF(Path(t['baseline_receipt']).parent/mode/'ADDRESS-WITNESS-ONLY.elf');assert SHA(elf.raw)==base['modes'][mode]['integrated_sha256'];address={n:w.symbol[n]['value']for n in base['modes'][mode]['undefined_symbols']};rows=[]
  for r in elf.relocations:
   s=elf.symbols[r['symbol_index']]
   va=(address[s['name']]if s['name']else 0)if s['index']==0 else s['value']if s['index']==0xfff1 else alloc[elf.sections[s['index']]['name']]['originalVA']+s['value'];va+=r['addend']
   if va in covered:rows.append(dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],section=r['section'],offset=r['offset'],type=r['type'],symbol=r['target'],symbol_type=s['type'],symbol_shndx=s['index'],addend=r['addend'],normalized_target=va))
  incoming[mode]=dict(object=str(obj),object_sha256=SHA(elf.raw),all6302_RELA_scanned=len(elf.relocations),all_incoming_to_new_union=rows)
 assert incoming['c']['all_incoming_to_new_union']==incoming['cpp']['all_incoming_to_new_union']
 required=[]
 for section in sorted({x['resolution']['provider']['section']for x in controls if 'provider'in x['resolution']}):
  storage=alloc[section];sec=e.byname[section];assert storage['kind']=='code'and sec['flags']==6 and sec['data']==raw[storage['originalVA']-0x8000:storage['originalVA']-0x8000+storage['bytes']];assert SHA(sec['data'])==storage['sha256'];p=sorted([p for p in providers if p['section']==section],key=lambda p:(p['elf_type']!=2,p['section_offset'],p['name']))[0];rows=[x for x in controls if x['resolution'].get('provider',{}).get('section')==section]
  required.append(dict(section=section,name=p['name'],originalVA=storage['originalVA'],bytes=storage['bytes'],sha256=storage['sha256'],real_provider=p['name'],provider_elf_type=p['elf_type'],provider_size=p['size'],provider_section_value=p['section_offset'],baseline_receipt=t['baseline_receipt'],baseline_receipt_sha256=t['baseline_receipt_sha256'],baseline_actual_object=t['baseline_actual_object'],baseline_actual_object_sha256=t['baseline_actual_object_sha256'],existing_RELA_count=sum(r['section']==section for r in e.relocations),new_module_must_not_reemit_existing_RELA=True,new_to_old_control_edges=[dict(sourcePC=x['originalPC'],source_width=instructions[x['originalPC']]['bytes'],raw_hex=instructions[x['originalPC']]['raw_hex'],targetPC=x['target'],is_fallthrough=False,provider_originalVA=x['resolution']['originalVA'],provider_addend=x['resolution']['addend'])for x in rows]))
 result=dict(schema='ID2966-materialized-callable-body-relations-v1',passed=t['passed'],triage_sha256=SHA((HERE/'body-triage.json').read_bytes()),source=t['source'],baseline_receipt_sha256=t['baseline_receipt_sha256'],requested_root_count=len(t['requested_entry_symbols']),followup_roots=t['appended_followup_roots'],new_code_bytes=len(covered),new_fragments=len(t['physical_fragments']),instructions=len(instructions),controls=controls,PCREL_pairs=pairs,normal_PCREL_pairs=len(pairs),LOW_format_counts=dict(collections.Counter(x['low_type']for x in pairs)),baseline_real_symbols=providers,required_existing_code_storage=required,GP_relative_sites=gp,new_code_views_required=[x for x in controls+pairs if x['resolution']['role']=='existing_storage_needs_instruction_boundary_view'],unprovided_control_targets=[x for x in controls if x['resolution']['role']in('prior_true_UND_identity_no_provider_or_extent','new_true_UND_no_provider_or_extent')],unprovided_materialized_targets=[x for x in pairs if x['resolution']['role']in('prior_true_UND_identity_no_provider_or_extent','new_true_UND_no_provider_or_extent')],all_incoming_actual_modes=incoming,shared_or_old_overlap_bytes=0,root_local_holes=[dict(entry=g['entry'],bytes=g['hole_bytes'])for g in t['graphs']if g['hole_bytes']],fixed_layout_fallthrough_contracts=[],existing_data_anchor_impact=t['existing_data_anchor_impact'],network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
 (HERE/'relationships.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('passed','requested_root_count','new_code_bytes','new_fragments','instructions','normal_PCREL_pairs','unprovided_control_targets','unprovided_materialized_targets','new_code_views_required')}))
if __name__=='__main__':main()
