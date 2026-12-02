"""Actual confirmed materialized callable fragments and bounded observed data; no inferred ABI."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent;SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x
TYPES={'R_RISCV_JAL':17,'R_RISCV_BRANCH':16,'R_RISCV_RVC_JUMP':45,'R_RISCV_RVC_BRANCH':44,'R_RISCV_PCREL_HI20':23,'R_RISCV_PCREL_LO12_I':24,'R_RISCV_PCREL_LO12_S':25,'R_RISCV_ADD32':35,'R_RISCV_SUB32':39}

def main():
 e=json.loads((ROOT/'cfg-proof.json').read_text());source=Path(e['source']['path']).read_bytes();assert SHA(source)==e['source']['sha256']and e['passed']
 sections=[];symbols=[];labels={};instructions={};external={};relocs=[];pairs=[];interior=[];gp=[];expressions=[]
 root_names={row['originalVA']:row['name']for row in e['requested_entry_symbols']};address_views={va:n for va,n in root_names.items()if n.startswith('__tsl9v4160_address_')};entries={va:('__tsl9v4160_captured_body_'+format(va,'x')if va in address_views else name)for va,name in root_names.items()}
 tables={t['originalVA']:t for t in e['tables']};literal_views={t['originalVA']:t for t in e['literal_readonly_views']};readonly={**tables,**literal_views};assert len(readonly)==len(tables)+len(literal_views);table_names={va:t['address_symbol']for va,t in readonly.items()if t.get('address_symbol')}
 for f in e['physical_fragments']:
  va=f['originalVA'];name='.text.tsl9v4160.materialized_callbacks_'+format(va,'x')
  section=dict(name=name,originalVA=va,bytes=f['bytes'],sha256=f['sha256'],kind='code',capture_role='bounded_original_materialized_callable_instruction_union',shared_storage_once=True);sections.append(section)
  for entry in [v for v in entries if va<=v<va+f['bytes']]:
   graph=next(g for g in e['graphs']if g['entry']==entry)
   symbols.append(dict(name=entries[entry],originalVA=entry,type='FUNC',elf_type=2,size=va+f['bytes']-entry,section=name,size_role='entry_to_shared_physical_fragment_end_not_original_function_extent',bounded_reachable_bytes=graph['reachable_bytes'],original_C_ABI_unproved=True))
 for va,alias in address_views.items():
  section=next(s for s in sections if s['kind']=='code'and s['originalVA']<=va<s['originalVA']+s['bytes'])
  symbols.append(dict(name=alias,originalVA=va,type='NOTYPE',elf_type=0,size=0,section=section['name'],role='original_opaque_name_actual_code_section_address_view_only',captured_body_helper=entries[va]))
 for i in e['instructions']:
  pc=i['va'];section=next(s for s in sections if s['originalVA']<=pc<s['originalVA']+s['bytes']);instructions[pc]=(section,i);labels[pc]='.Lmaterialized_callbacks_'+format(pc,'08x')
 direct_sites={};materialized_sites={}
 for pc,(_,node)in instructions.items():
  v=int.from_bytes(bytes.fromhex(node['raw_hex']),'little');target=None
  if node['bytes']==4:
   op=v&127
   if op==0x17:
    low=struct.unpack_from('<I',source,pc+4-0x8000)[0];assert low&127 in[3,0x13,0x23]and(low>>15)&31==(v>>7)&31
    imm=(((low>>25)<<5)|((low>>7)&31))if low&127==0x23 else low>>20;va=(pc+SX(v&0xfffff000,32)+SX(imm,12))&0xffffffff
    materialized_sites.setdefault(va,[]).append(pc)
   elif op==0x6f:target=pc+SX(((v>>31)&1)<<20|((v>>21)&1023)<<1|((v>>20)&1)<<11|((v>>12)&255)<<12,21)
   elif op==0x63:target=pc+SX(((v>>31)&1)<<12|((v>>25)&63)<<5|((v>>8)&15)<<1|((v>>7)&1)<<11,13)
  elif v&3==1 and v>>13 in[1,5,6,7]:
   if v>>13 in[1,5]:delta=SX(((v>>12)&1)<<11|((v>>11)&1)<<4|((v>>9)&3)<<8|((v>>8)&1)<<10|((v>>7)&1)<<6|((v>>6)&1)<<7|((v>>3)&7)<<1|((v>>2)&1)<<5,12)
   else:delta=SX(((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5,9)
   target=pc+delta
  if target is not None:direct_sites.setdefault(target,[]).append(pc)
 mixed_VAs=set(direct_sites)&set(materialized_sites)
 for va,t in readonly.items():
  relative=va in tables;stem='relative_table_'if relative else('readonly_view_'if t.get('address_symbol')else'observed_fragment_');section='.rodata.tsl9v4160.'+stem+format(va,'x');carrier='__tsl9v4160_'+stem+format(va,'x')
  initial=bytes(t['bytes'])if relative else source[va-0x8000:va-0x8000+t['bytes']]
  sections.append(dict(name=section,originalVA=va,bytes=t['bytes'],sha256=t['sha256'],kind='RO',pre_relocation_sha256=SHA(initial),capture_role='finite_consumer_proved_read_domain_not_original_object_extent',pre_relocation_representation='symbolic_relative32_initial_zero'if relative else'exact_original_literal_read_domain',initial_bytes_are_symbolic_expression_zeros=relative,alignment=4 if relative else 1))
  symbols.append(dict(name=carrier,originalVA=va,type='OBJECT',elf_type=1,size=t['bytes'],section=section,role='finite_relative32_carrier_only'if relative else'finite_literal_read_carrier_only',full_original_object_extent_proved=False))
  if t.get('address_symbol'):symbols.append(dict(name=t['address_symbol'],originalVA=va,type='NOTYPE',elf_type=0,size=0,section=section,role='original_address_identity_finite_RO_section_view_no_original_object_type_claim',carrier=carrier))
 prior_by_va={}
 for name,va in e['prior_undefined_symbol_identity'].items():prior_by_va.setdefault(va,[]).append(name)
 views={v['originalVA']:v for v in e['existing_code_views']}
 def use(name,base,role,original_target,addend=0,identity='new_unimplemented_reference'):
  if name not in external:
   external[name]=dict(originalVA=base,role=identity,reference_roles=[],referenced_original_VAs=[],numeric_binding_is_provider=False,prior_role_evidence=e['prior_UND_role_evidence'].get(name,[]))
   if any('materializ'in row['metadata'].get('role','').lower()or any('materializ'in role.lower()for role in row['metadata'].get('reference_roles',[]))for row in external[name]['prior_role_evidence']):external[name]['reference_roles'].append('prior_materialized_address_use_pinned_plan')
   actual=[p for p in e['baseline_real_symbols']if p['name']==name]
   if actual:external[name]['existing_actual_provider_contract']=actual
  meta=external[name];assert meta['originalVA']==base
  if meta['role']!=identity:
   assert {meta['role'],identity}<={'existing_actual_section_relative_provider_reference','existing_actual_provider_plus_interior_offset'}
   meta['role']='existing_actual_section_relative_provider_reference'
  if identity not in meta.setdefault('reference_identity_roles',[]):meta['reference_identity_roles'].append(identity)
  if role not in meta['reference_roles']:meta['reference_roles'].append(role)
  if original_target not in meta['referenced_original_VAs']:meta['referenced_original_VAs'].append(original_target)
  return name,base,addend
 def ref(va,role):
  if va in address_views:return address_views[va],va,0
  if va in entries:return entries[va],va,0
  if va in labels:return labels[va],va,0
  if va in table_names:return table_names[va],va,0
  if va in views:
   v=views[va];return use(v['name'],va,role,va,identity='existing_code_section_relative_view_no_storage')
  if va in prior_by_va:
   name=sorted(prior_by_va[va],key=lambda n:(not n.startswith('__tsl9v4160_address_'),n))[0]
   return use(name,va,role,va,identity='prior_opaque_address_identity_preserved'if name.startswith('__tsl9v4160_address_')else'prior_unprovided_symbol_identity_preserved')
  exact=[p for p in e['baseline_real_symbols']if p['originalVA']==va]
  if exact:
   p=sorted(exact,key=lambda p:(not p['name'].startswith('__tsl9v4160_data_')if va>=0x20000000 else p['elf_type']!=2,p['name']))[0]
   identity='existing_actual_section_relative_provider_reference'
   if p['name']=='__tsl9v4160_ram':identity='existing_actual_RAM_carrier_address_reference'
   elif p['name'].startswith('__tsl9v4160_existing_code_'):identity='existing_code_section_relative_view_no_storage'
   elif va>=0x20000000 and p['elf_type']==0 and p['size']==0:identity='data_address_only_reference_existing_section_relative_view_no_storage_or_value_provider'
   return use(p['name'],va,role,va,identity=identity)
  containing=[p for p in e['baseline_real_symbols']if p['size']and p['originalVA']<va<p['originalVA']+p['size']]
  if containing:
   p=sorted(containing,key=lambda p:(p['size'],p['name']))[0];a=va-p['originalVA'];interior.append(dict(target=va,provider=p['name'],provider_originalVA=p['originalVA'],addend=a,role=role))
   return use(p['name'],p['originalVA'],role,va,a,'existing_actual_RAM_carrier_address_reference'if p['name']=='__tsl9v4160_ram'else'existing_actual_provider_plus_interior_offset')
  prefix='data_'if va>=0x20000000 else('address_'if va in mixed_VAs else('call_'if role=='direct_control_target'else'address_'))
  identity='data_address_only_no_storage_or_value_provider'if va>=0x20000000 else('unprovided_mixed_materialized_and_direct_address_NOTYPE'if va in mixed_VAs else('unprovided_direct_code_entry'if role=='direct_control_target'else'opaque_materialized_address_no_extent_or_type_provider'))
  return use('__tsl9v4160_'+prefix+format(va,'x'),va,role,va,identity=identity)
 def add(section,pc,typ,name,base,addend=0,role=None):
  relocs.append(dict(section=section['name'],originalPC=pc,offset=pc-section['originalVA'],type=typ,type_number=TYPES[typ],target=name,target_originalVA=base,addend=addend,final_original_target=(base+addend)&0xffffffff,role=role or 'code_semantic_relocation'))
 for pc,(section,i)in sorted(instructions.items()):
  v=int.from_bytes(bytes.fromhex(i['raw_hex']),'little')
  if i['bytes']==4:
   op=v&127
   if op==0x17:
    low=struct.unpack_from('<I',source,pc+4-0x8000)[0];assert low&127 in[3,0x13,0x23]and(low>>15)&31==(v>>7)&31
    imm=(((low>>25)<<5)|((low>>7)&31))if low&127==0x23 else low>>20;va=(pc+SX(v&0xfffff000,32)+SX(imm,12))&0xffffffff
    n,base,a=ref(va,'PC_relative_materialized_address_or_load_store');add(section,pc,'R_RISCV_PCREL_HI20',n,base,a)
    lowsection=instructions[pc+4][0];add(lowsection,pc+4,'R_RISCV_PCREL_LO12_S'if low&127==0x23 else'R_RISCV_PCREL_LO12_I',labels[pc],pc)
    pairs.append(dict(highPC=pc,lowPC=pc+4,target=va,low_format='S'if low&127==0x23 else'I'))
   elif op==0x6f:
    va=pc+SX(((v>>31)&1)<<20|((v>>21)&1023)<<1|((v>>20)&1)<<11|((v>>12)&255)<<12,21);n,base,a=ref(va,'direct_control_target');add(section,pc,'R_RISCV_JAL',n,base,a)
   elif op==0x63:
    va=pc+SX(((v>>31)&1)<<12|((v>>25)&63)<<5|((v>>8)&15)<<1|((v>>7)&1)<<11,13);n,base,a=ref(va,'direct_control_target');add(section,pc,'R_RISCV_BRANCH',n,base,a)
   if op in[3,0x13,0x23]and(v>>15)&31==3:
    imm=(((v>>25)<<5)|((v>>7)&31))if op==0x23 else v>>20;gp.append(dict(originalPC=pc,numeric_address=0x20004000+SX(imm,12),opcode=i['disassembly'],runtime_value_unknown=True))
  elif v&3==1 and v>>13 in[1,5,6,7]:
   if v>>13 in[1,5]:delta=SX(((v>>12)&1)<<11|((v>>11)&1)<<4|((v>>9)&3)<<8|((v>>8)&1)<<10|((v>>7)&1)<<6|((v>>6)&1)<<7|((v>>3)&7)<<1|((v>>2)&1)<<5,12);typ='R_RISCV_RVC_JUMP'
   else:delta=SX(((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5,9);typ='R_RISCV_RVC_BRANCH'
   n,base,a=ref(pc+delta,'direct_control_target');add(section,pc,typ,n,base,a)
 for va,t in tables.items():
  section=next(s for s in sections if s['kind']=='RO'and s['originalVA']==va)
  for word in t['entries']:
   offset=word['index']*4;pc=va+offset;target=word['target'];raw=struct.unpack_from('<I',source,pc-0x8000)[0]
   assert raw==word['raw_u32']and(target-va)&0xffffffff==raw and target in instructions
   tn,tv,ta=ref(target,'relative32_proved_local_code_target');bn,bv,ba=ref(va,'relative32_table_base')
   add(section,pc,'R_RISCV_ADD32',tn,tv,ta,'relative32_target_operand');add(section,pc,'R_RISCV_SUB32',bn,bv,ba,'relative32_base_operand')
   expressions.append(dict(section=section['name'],offset=offset,originalPC=pc,initial_u32=0,target_symbol=tn,target_originalVA=tv,target_addend=ta,base_symbol=bn,base_originalVA=bv,base_addend=ba,original_u32=raw,formula='(initial_u32 + target_symbol + target_addend - base_symbol - base_addend) modulo 2^32',required_same_site_type_numbers=[35,39],original_target=target,finite_consumer_domain=True))
 relocs.sort(key=lambda r:(r['originalPC'],r['type_number']));asm=['.option push','.option norelax']
 for section in sections:
  va=section['originalVA'];code=section['kind']=='code';asm+=['.section '+section['name']+',"'+('ax'if code else'a')+'",@progbits','.balign '+('2'if code else str(section.get('alignment',1)))]
  if code:
   for pc,(s,i)in sorted(instructions.items()):
    if s!=section:continue
    if pc in entries:asm+=['.globl '+entries[pc],'.type '+entries[pc]+',@function',entries[pc]+':']
    if pc in address_views:
     alias=address_views[pc];asm+=['.globl '+alias,'.type '+alias+',@notype',alias+':']
    asm+=[labels[pc]+':',('.4byte 'if i['bytes']==4 else'.2byte ')+hex(int.from_bytes(bytes.fromhex(i['raw_hex']),'little'))+' # sourceVA'+format(pc,'x')]
    for rel in [r for r in relocs if r['originalPC']==pc and r['section']==section['name']]:asm.append('.reloc '+labels[pc]+','+rel['type']+','+rel['target']+(' + '+str(rel['addend'])if rel['addend']else''))
   for symbol in [s for s in symbols if s['section']==section['name']]:asm.append('.size '+symbol['name']+','+str(symbol['size']))
  else:
   for symbol in [s for s in symbols if s['section']==section['name']]:asm+=['.globl '+symbol['name'],'.type '+symbol['name']+',@'+('object'if symbol['elf_type']==1 else'notype'),symbol['name']+':']
   if va in literal_views:
    data=source[va-0x8000:va-0x8000+section['bytes']]
    for off in range(0,len(data),16):asm.append('.byte '+','.join(hex(x)for x in data[off:off+16])+' # finite original literal read domain')
   else:
    for expression in [x for x in expressions if x['section']==section['name']]:
     label='.Ltable_word_'+format(expression['originalPC'],'x');asm+=[label+':','.4byte 0 # symbolic target-base; never copy the encoded delta']
     for rel in [r for r in relocs if r['section']==section['name']and r['offset']==expression['offset']]:asm.append('.reloc '+label+','+rel['type']+','+rel['target']+(' + '+str(rel['addend'])if rel['addend']else''))
   for symbol in [s for s in symbols if s['section']==section['name']]:asm.append('.size '+symbol['name']+','+str(symbol['size']))
 asm.append('.option pop');src=ROOT/'src';src.mkdir(exist_ok=True)
 (src/'materialized_callbacks_native.c').write_text('#include "materialized_callbacks_native.h"\n/* Bounded confirmed codepointer bodies with semantic relocation operands. No inferred C ABI. */\n__asm__(\n'+'\n'.join('    '+json.dumps(line+'\n')for line in asm)+'\n);\n')
 (src/'materialized_callbacks_native.h').write_text('#ifndef TSL9_V4160_MATERIALIZED_CALLBACKS_NATIVE_H\n#define TSL9_V4160_MATERIALIZED_CALLBACKS_NATIVE_H\n/* Linker-visible fragment/address symbols only; no inferred C-callable prototypes. */\n#endif\n')
 (ROOT/'component.ld').write_text('ENTRY('+entries[min(entries)]+')\nSECTIONS {\n'+''.join('  '+s['name']+' '+hex(s['originalVA'])+' : { KEEP(*('+s['name']+')) }\n  ASSERT(SIZEOF('+s['name']+') == '+str(s['bytes'])+', "capture-size")\n'for s in sorted(sections,key=lambda row:row['originalVA']))+' /DISCARD/ : { *(.comment) *(.note*) }\n}\n')
 (ROOT/'address-witness.ld').write_text('/* ADDRESS-WITNESS ONLY: numeric bindings are not providers. */\n'+''.join(n+' = '+hex(m['originalVA'])+';\n'for n,m in sorted(external.items())))
 plan=dict(schema='ID2966-materialized-callable-bodies-native-plan-v1',source_firmware_sha256=SHA(source),CFG_review_sha256=SHA((ROOT/'cfg-proof.json').read_bytes()),baseline_receipt_sha256=e['baseline_receipt_sha256'],sections=sections,defined_symbols=symbols,relocations=relocs,relative32_expressions=expressions,relative32_relocation_multiplicity='exactly one ADD32 and one SUB32 at each declared word; preserve same-site lists',relative32_pre_relocation_initial_words_zero=True,relative32_final_words_original_bytes_equal_required=True,local_labels=[dict(name=n,originalVA=va)for va,n in sorted(labels.items())],existing_code_views=e['existing_code_views'],expected_undefined_symbols=external,allocated_bytes=sum(s['bytes']for s in sections),code_bytes=sum(s['bytes']for s in sections if s['kind']=='code'),RO_bytes=sum(s['bytes']for s in sections if s['kind']=='RO'),section_count=len(sections),entry_count=len(entries),requested_confirmed_callable_seeds=e['root_count'],appended_followup_roots=e['appended_followup_roots'],finite_case_targets_use_local_instruction_labels=True,fixed_layout_fallthrough_contracts=e['fixed_layout_fallthrough_contracts'],required_existing_code_storage=e['required_existing_code_storage'],PCREL_pair_count=len(pairs),PCREL_pairs=pairs,total_direct_control_relocations=sum(r['type_number']in[16,17,44,45]for r in relocs),interior_provider_addends=interior,GP_RAM_contract=dict(required_GP=0x20004000,parent_carrier='__tsl9v4160_ram[35160]',new_RAM_allocated=False,sites=gp,runtime_values_unknown=True),dynamic_pointer_obligations=dict(prior_unknown_pointer_obligations_preserved=True,new_unresolved_indirect_sites=e['remaining_indirect_transfer_sites'],finite_dispatch_proofs=e['finite_dispatch_proofs']),case_CFG_policy='family-local reachable graph; external unconditional edges retained as obligations; source function extent and ABI unknown',FUNC_sizes_only_entry_to_physical_fragment_end=True,source_C_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
 plan['required_existing_readonly_storage']=e.get('required_existing_readonly_storage',[]);plan['observed_readonly_domains']=e.get('observed_readonly_domains',[]);plan['existing_data_anchor_impact']=e['existing_data_anchor_impact']
 plan['callback_consumer_certificate']=e['callback_consumer_certificate'];plan['literal_readonly_views']=e['literal_readonly_views'];plan['mixed_external_address_uses']=[dict(name=name,originalVA=meta['originalVA'],direct_source_PCs=sorted(set(direct_sites.get(meta['originalVA'],[]))),materialization_source_PCs=sorted(set(materialized_sites.get(meta['originalVA'],[]))),expected_UND_ELF_type=0,source_C_ABI_or_original_type_unproved=True)for name,meta in external.items()if meta['originalVA']in mixed_VAs and not meta.get('existing_actual_provider_contract')];plan['distinct_undefined_original_VAs']=len({meta['originalVA']for meta in external.values()});(ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 print(json.dumps(dict(code=plan['code_bytes'],RO=plan['RO_bytes'],sections=len(sections),FUNC=len(entries),OBJECT=len(readonly),NOTYPE=sum(s['elf_type']==0 for s in symbols),relocations=len(relocs),control=plan['total_direct_control_relocations'],PCREL_pairs=len(pairs),relative32_words=len(expressions),strict_UND=len(external),nonzero_addends=len(interior))))

if __name__=='__main__':main()
