"""All 71 entry fragments, no filler, no inferred opaque code providers."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x
TYPES={'R_RISCV_JAL':17,'R_RISCV_BRANCH':16,'R_RISCV_RVC_JUMP':45,'R_RISCV_RVC_BRANCH':44,'R_RISCV_PCREL_HI20':23,'R_RISCV_PCREL_LO12_I':24,'R_RISCV_PCREL_LO12_S':25}
def cj(h):return SX(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)

def main():
 e=json.loads((ROOT/'cfg-proof.json').read_text());b=Path(e['source']['path']).read_bytes();assert SHA(b)==e['source']['sha256'] and e['passed'] and not e['overlaps_with_baseline']
 sections=[];symbols=[];instructions={};labels={};entries={g['entry']:g['symbol']for g in e['graphs']};external={};relocs=[];self_bases=[];pairs=[];interior=[];gp=[];reference_by_VA={}
 for f in e['physical_fragments']:
  va=f['originalVA'];name='.text.tsl9v4160.direct_expansion_'+format(va,'x')
  s=dict(name=name,originalVA=va,bytes=f['bytes'],sha256=f['sha256'],kind='code',capture_role=f['role'],owner_entries=f['owner_entries']);sections.append(s)
  for entry in f['owner_entries']:
   if entry==va:
    g=next(g for g in e['graphs']if g['entry']==entry)
    symbols.append(dict(name=entries[entry],originalVA=entry,type='FUNC',elf_type=2,size=f['bytes'],section=name,size_role='entry_actual_fragment_only_not_full_original_function_extent',total_bounded_reachable_bytes=g['reachable_bytes'],bounded_span_bytes=g['span']['bytes'],hole_bytes=g['hole_bytes'],external_local_domain_edges=g['outside_local_domain_targets'],cold_fragment_sections=['.text.tsl9v4160.direct_expansion_'+format(other['originalVA'],'x')for other in e['physical_fragments']if entry in other['owner_entries'] and other['originalVA']!=entry],original_C_ABI_unproved=True))
 for g in e['graphs']:
  for i in g['instructions']:
   pc=i['va'];s=next(s for s in sections if s['originalVA']<=pc<s['originalVA']+s['bytes'])
   if pc in instructions:assert instructions[pc][1]['raw_hex']==i['raw_hex']
   instructions[pc]=(s,i);labels[pc]='.Ldirect_expansion_'+format(pc,'08x')
 prior_by_va={}
 for name,va in e['prior_undefined_symbol_identity'].items():prior_by_va.setdefault(va,[]).append(name)
 def use(name,base,role,original_target,addend=0,identity='new_unimplemented_reference'):
  if name not in external:
   previous=e['prior_UND_role_evidence'].get(name,[])
   external[name]=dict(originalVA=base,role=identity,reference_roles=[],referenced_original_VAs=[],numeric_binding_is_provider=False,prior_role_evidence=previous)
   if any('materialized_address'in row['metadata'].get('role','')for row in previous):external[name]['reference_roles'].append('prior_materialized_address_use_pinned_plan')
   actual=[p for p in e['baseline_real_symbols']if p['name']==name]
   if actual:external[name]['existing_actual_provider_contract']=actual
  m=external[name];assert m['originalVA']==base
  if role not in m['reference_roles']:m['reference_roles'].append(role)
  if original_target not in m['referenced_original_VAs']:m['referenced_original_VAs'].append(original_target)
  reference_by_VA[original_target]=(name,base,addend,identity)
  return name,base,addend
 def ref(va,role):
  # Real captured instruction labels resolve direct edges without new storage.
  if va in entries:return entries[va],va,0
  if va in labels:return labels[va],va,0
  if va in reference_by_VA:
   n,base,a,identity=reference_by_VA[va];return use(n,base,role,va,a,identity)
  # Preserve an existing opaque identity even when newly used by direct control.
  if va in prior_by_va:
   name=sorted(prior_by_va[va],key=lambda n:(not n.startswith('__tsl9v4160_address_'),n))[0]
   identity='prior_opaque_address_identity_preserved'if name.startswith('__tsl9v4160_address_')else'prior_unprovided_symbol_identity_preserved'
   return use(name,va,role,va,identity=identity)
  exact=[p for p in e['baseline_real_symbols']if p['originalVA']==va]
  if exact:
   p=sorted(exact,key=lambda p:(not p['name'].startswith('__tsl9v4160_data_')if va>=0x20000000 else p['elf_type']!=2,p['name']))[0]
   identity='existing_actual_section_relative_provider_reference'
   if p['name']=='__tsl9v4160_ram':identity='existing_actual_RAM_carrier_address_reference'
   elif va>=0x20000000 and p['elf_type']==0 and p['size']==0:identity='data_address_only_reference_existing_section_relative_view_no_storage_or_value_provider'
   return use(p['name'],va,role,va,identity=identity)
  containing=[p for p in e['baseline_real_symbols']if p['size'] and p['originalVA']<va<p['originalVA']+p['size']]
  if containing:
   p=sorted(containing,key=lambda p:(p['size'],p['name']))[0];addend=va-p['originalVA'];interior.append(dict(target=va,provider=p['name'],provider_originalVA=p['originalVA'],addend=addend,role=role))
   identity='existing_actual_RAM_carrier_address_reference'if p['name']=='__tsl9v4160_ram'else'existing_actual_provider_plus_interior_offset'
   return use(p['name'],p['originalVA'],role,va,addend,identity)
  prefix='data_'if va>=0x20000000 else('call_'if role=='direct_control_target'else'address_')
  identity='RAM_address_only_no_storage_or_value'if va>=0x20000000 else('unprovided_direct_code_entry'if role=='direct_control_target'else'opaque_materialized_address_no_extent_or_type_provider')
  return use('__tsl9v4160_'+prefix+format(va,'x'),va,role,va,identity=identity)
 def add(s,pc,typ,name,base,addend=0):relocs.append(dict(section=s['name'],originalPC=pc,offset=pc-s['originalVA'],type=typ,type_number=TYPES[typ],target=name,target_originalVA=base,addend=addend,final_original_target=(base+addend)&0xffffffff))
 for pc,(s,i)in sorted(instructions.items()):
  v=int.from_bytes(bytes.fromhex(i['raw_hex']),'little')
  if i['bytes']==4:
   op=v&127
   if op==0x17:
    if pc in [0x8550,0x85ae]:
     assert v==0x297 and struct.unpack_from('<H',b,pc+4-0x8000)[0]==0x9696
     add(s,pc,'R_RISCV_PCREL_HI20',labels[pc],pc)
     context_end=0x855a if pc==0x8550 else 0x85bc
     domain=e['local_dispatch_certificate']['first_dispatch'if pc==0x8550 else'second_dispatch']
     self_bases.append(dict(originalPC=pc,raw_hex=i['raw_hex'],upper_immediate=0,target=pc,low_relocation_absent=True,role='self_PC_base_for_certified_local_dispatch',following_C_ADD_PC=pc+4,indirect_transfer_PC=0x8556 if pc==0x8550 else 0x85b6,raw_context=dict(originalVA=pc,end_exclusive=context_end,raw_hex=b[pc-0x8000:context_end-0x8000].hex(),sha256=SHA(b[pc-0x8000:context_end-0x8000])),uncaptured_dispatch_domain_unknown=False,finite_local_targets=[row['target']for row in domain['finite_targets']],index_domain=domain['domain'],certificate_sha256=e['local_dispatch_certificate']['sha256'],fixed_original_VA_witness_only=True,arbitrary_fragment_relocation_safe_not_claimed=True));continue
    lo=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert lo&127 in[3,0x13,0x23]and(lo>>15)&31==(v>>7)&31
    imm=(((lo>>25)<<5)|((lo>>7)&31))if lo&127==0x23 else lo>>20;va=(pc+SX(v&0xfffff000,32)+SX(imm,12))&0xffffffff
    n,base,a=ref(va,'PC_relative_materialized_address_or_load_store');add(s,pc,'R_RISCV_PCREL_HI20',n,base,a);add(s,pc+4,'R_RISCV_PCREL_LO12_S'if lo&127==0x23 else'R_RISCV_PCREL_LO12_I',labels[pc],pc)
    pairs.append(dict(highPC=pc,lowPC=pc+4,target=va,low_format='S'if lo&127==0x23 else'I'))
   elif op==0x6f:
    va=pc+SX(((v>>31)&1)<<20|((v>>21)&1023)<<1|((v>>20)&1)<<11|((v>>12)&255)<<12,21);n,base,a=ref(va,'direct_control_target');add(s,pc,'R_RISCV_JAL',n,base,a)
   elif op==0x63:
    va=pc+SX(((v>>31)&1)<<12|((v>>25)&63)<<5|((v>>8)&15)<<1|((v>>7)&1)<<11,13);n,base,a=ref(va,'direct_control_target');add(s,pc,'R_RISCV_BRANCH',n,base,a)
   if op in[3,0x13,0x23]and(v>>15)&31==3:
    imm=(((v>>25)<<5)|((v>>7)&31))if op==0x23 else v>>20;gp.append(dict(originalPC=pc,numeric_address=0x20004000+SX(imm,12),opcode=i['disassembly']))
  else:
   q=v&3;f3=v>>13
   if q==1 and f3 in[1,5]:
    n,base,a=ref(pc+cj(v),'direct_control_target');add(s,pc,'R_RISCV_RVC_JUMP',n,base,a)
   elif q==1 and f3 in[6,7]:
    va=pc+SX(((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5,9);n,base,a=ref(va,'direct_control_target');add(s,pc,'R_RISCV_RVC_BRANCH',n,base,a)
 relocs.sort(key=lambda r:r['originalPC']);asm=['.option push','.option norelax']
 for s in sections:
  va=s['originalVA'];asm+=['.section '+s['name']+',"ax",@progbits','.balign 2']
  if va in entries:asm+=['.globl '+entries[va],'.type '+entries[va]+',@function',entries[va]+':']
  for pc,(section,i)in sorted(instructions.items()):
   if section!=s:continue
   value=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');asm+=[labels[pc]+':',('.4byte 'if i['bytes']==4 else'.2byte ')+hex(value)+' # sourceVA'+format(pc,'x')]
   for r in[r for r in relocs if r['originalPC']==pc]:asm.append('.reloc '+labels[pc]+', '+r['type']+', '+r['target']+(' + '+str(r['addend'])if r['addend']else''))
  if va in entries:asm.append('.size '+entries[va]+','+str(s['bytes']))
 asm.append('.option pop');src=ROOT/'src';src.mkdir(exist_ok=True)
 (src/'direct_expansion_native.c').write_text('#include "direct_expansion_native.h"\n/* Reachable fragments only. FUNC size covers entry fragment, not original function. */\n__asm__(\n'+'\n'.join('    '+json.dumps(s+'\n')for s in asm)+'\n);\n',encoding='utf-8')
 (src/'direct_expansion_native.h').write_text('#ifndef TSL9_V4160_DIRECT_EXPANSION_NATIVE_H\n#define TSL9_V4160_DIRECT_EXPANSION_NATIVE_H\n/* Exact instruction fragments; no inferred C prototypes or runtime ABI. */\n#endif\n',encoding='utf-8')
 (ROOT/'component.ld').write_text('ENTRY(__tsl9v4160_call_81aa)\nSECTIONS {\n'+''.join('  '+s['name']+' '+hex(s['originalVA'])+' : { KEEP(*('+s['name']+')) }\n  ASSERT(SIZEOF('+s['name']+') == '+str(s['bytes'])+', "fragment-size")\n'for s in sections)+'  /DISCARD/ : { *(.comment) *(.note*) }\n}\n',encoding='utf-8')
 (ROOT/'address-witness.ld').write_text('/* ADDRESS-WITNESS ONLY: numeric bindings are not providers. */\n'+''.join(n+' = '+hex(m['originalVA'])+';\n'for n,m in sorted(external.items())),encoding='utf-8')
 plan=dict(schema='ID2966-all71-direct-fragment-native-plan-v1',source_firmware_sha256=SHA(b),CFG_review_sha256=SHA((ROOT/'cfg-proof.json').read_bytes()),sections=sections,defined_symbols=symbols,relocations=relocs,local_labels=[dict(name=n,originalVA=v)for v,n in sorted(labels.items())],expected_undefined_symbols=external,allocated_bytes=sum(s['bytes']for s in sections),section_count=len(sections),entry_count=len(entries),FUNC_sizes_only_actual_entry_fragment=True,source_C_ABI_proved=False,PCREL_pair_count=len(pairs),PCREL_pairs=pairs,self_PC_dispatch_bases=self_bases,total_direct_control_relocations=sum(r['type_number']in[16,17,44,45]for r in relocs),interior_provider_addends=interior,overlap_with_existing_native_sections=False,baseline_receipt_sha256=e['baseline_receipt_sha256'],holes_not_allocated=True,all_17_previous_difficult_entries_included=True,dynamic_pointer_obligations=dict(prior_unknown_pointer_obligations_preserved=True,new_captured_sites=e['indirect_transfer_sites'],computed_local_dispatch_domains=self_bases,computed_dispatch_missing_domain=[]),GP_RAM_contract=dict(required_GP=0x20004000,parent_carrier='__tsl9v4160_ram[35160]',new_RAM_allocated=False,sites=gp,runtime_values_unknown=True),prior_undefined_alias_names_by_VA={str(va):names for va,names in prior_by_va.items()if len(names)>1},network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
 (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(bytes=plan['allocated_bytes'],sections=len(sections),FUNC=len(symbols),relocations=len(relocs),PCREL_pairs=len(pairs),self_PC_bases=len(self_bases),control=plan['total_direct_control_relocations'],strict_UND=len(external),distinct_UND_VA=len({m['originalVA']for m in external.values()}),nonzero_addends=len(interior))))

if __name__=='__main__':main()
