"""Reproducible exact instructions with semantic relocations, no ABI invention."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
TYPES={'R_RISCV_JAL':17,'R_RISCV_BRANCH':16,'R_RISCV_RVC_JUMP':45,'R_RISCV_RVC_BRANCH':44,'R_RISCV_PCREL_HI20':23,'R_RISCV_PCREL_LO12_I':24,'R_RISCV_PCREL_LO12_S':25}
def cj(h):return SX(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)

def main():
 e=json.loads((ROOT/'cfg-review.json').read_text());b=Path(e['source']['path']).read_bytes();assert SHA(b)==e['source']['sha256'] and e['passed'] and not e['overlaps_with_baseline']
 sections=[];symbols=[];instructions={};labels={};entries={};external={};relocs=[];aliases={}
 for g in sorted(e['graphs'],key=lambda g:g['entry']):
  x=g['captured_extent'];va=g['entry'];name='.text.tsl9v4160.callback_'+format(va,'x')
  func='__tsl9v4160_'+('call_' if va in [0x176f8,0x178f8] else 'captured_body_')+format(va,'x')
  s=dict(name=name,originalVA=va,bytes=x['bytes'],sha256=x['sha256'],kind='code');sections.append(s);entries[va]=func
  symbols.append(dict(name=func,originalVA=va,type='FUNC',elf_type=2,size=x['bytes'],section=name,role='captured_original_instruction_body_no_C_ABI_assertion'))
  if va not in [0x176f8,0x178f8]:
   alias='__tsl9v4160_address_'+format(va,'x');aliases[va]=alias
   symbols.append(dict(name=alias,originalVA=va,type='NOTYPE',elf_type=0,size=0,section=name,role='original_opaque_name_code_section_address_view_only'))
  for i in g['instructions']:instructions[i['va']]=(s,i);labels[i['va']]='.Lcallback_'+format(i['va'],'08x')
 def ref(va,role):
  if va in entries:return entries[va],va
  if va in labels:return labels[va],va
  prefix='data_' if va>=0x20000000 else ('call_' if role=='unimplemented_direct_code_entry' else 'address_')
  name='__tsl9v4160_'+prefix+format(va,'x');meta=dict(originalVA=va,role=role,numeric_binding_is_provider=False)
  assert name not in external or external[name]==meta;external[name]=meta;return name,va
 def add(s,pc,typ,target,va):relocs.append(dict(section=s['name'],originalPC=pc,offset=pc-s['originalVA'],type=typ,type_number=TYPES[typ],target=target,target_originalVA=va,addend=0))
 for pc,(s,i) in sorted(instructions.items()):
  v=int.from_bytes(bytes.fromhex(i['raw_hex']),'little')
  if i['bytes']==4:
   op=v&127
   if op==0x17:
    lo=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert lo&127 in [3,0x13,0x23] and (lo>>15)&31==(v>>7)&31
    imm=(((lo>>25)<<5)|((lo>>7)&31)) if lo&127==0x23 else lo>>20
    va=(pc+SX(v&0xfffff000,32)+SX(imm,12))&0xffffffff
    role='data_address_only_reference_no_storage_or_value_provider' if va>=0x20000000 else 'opaque_materialized_address_no_extent_or_type_provider'
    name,target=ref(va,role);add(s,pc,'R_RISCV_PCREL_HI20',name,target);add(s,pc+4,'R_RISCV_PCREL_LO12_S' if lo&127==0x23 else 'R_RISCV_PCREL_LO12_I',labels[pc],pc)
   elif op==0x6f:
    va=pc+SX(((v>>31)&1)<<20|((v>>21)&1023)<<1|((v>>20)&1)<<11|((v>>12)&255)<<12,21);n,target=ref(va,'unimplemented_direct_code_entry');add(s,pc,'R_RISCV_JAL',n,target)
   elif op==0x63:
    va=pc+SX(((v>>31)&1)<<12|((v>>25)&63)<<5|((v>>8)&15)<<1|((v>>7)&1)<<11,13);n,target=ref(va,'unimplemented_direct_code_entry');add(s,pc,'R_RISCV_BRANCH',n,target)
  else:
   q=v&3;f3=v>>13
   if q==1 and f3 in [1,5]:
    n,target=ref(pc+cj(v),'unimplemented_direct_code_entry');add(s,pc,'R_RISCV_RVC_JUMP',n,target)
   elif q==1 and f3 in [6,7]:
    va=pc+SX(((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5,9);n,target=ref(va,'unimplemented_direct_code_entry');add(s,pc,'R_RISCV_RVC_BRANCH',n,target)
 relocs.sort(key=lambda r:r['originalPC']);asm=['.option push','.option norelax']
 for s in sections:
  va=s['originalVA'];func=entries[va];asm+=['.section '+s['name']+',"ax",@progbits','.balign 2','.globl '+func,'.type '+func+',@function',func+':']
  if va in aliases:
   a=aliases[va];asm+=['.globl '+a,'.type '+a+',@notype',a+':','.size '+a+',0']
  for pc,(section,i) in sorted(instructions.items()):
   if section!=s:continue
   value=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');asm+=[labels[pc]+':',('.4byte ' if i['bytes']==4 else '.2byte ')+hex(value)+' # sourceVA'+format(pc,'x')]
   for r in [r for r in relocs if r['originalPC']==pc]:asm.append('.reloc '+labels[pc]+', '+r['type']+', '+r['target'])
  asm.append('.size '+func+','+str(s['bytes']))
 asm.append('.option pop');src=ROOT/'src';src.mkdir(exist_ok=True)
 (src/'callback_native.c').write_text('#include "callback_native.h"\n/* Original instructions only; no recovered source ABI or hardware assertion. */\n__asm__(\n'+'\n'.join('    '+json.dumps(s+'\n') for s in asm)+'\n);\n',encoding='utf-8')
 (src/'callback_native.h').write_text('#ifndef TSL9_V4160_CALLBACK_NATIVE_H\n#define TSL9_V4160_CALLBACK_NATIVE_H\n/* Assembly labels are documented by plan.json. No unproved C prototypes. */\n#endif\n',encoding='utf-8')
 (ROOT/'component.ld').write_text('ENTRY(__tsl9v4160_call_176f8)\nSECTIONS {\n'+''.join('  '+s['name']+' '+hex(s['originalVA'])+' : { KEEP(*('+s['name']+')) }\n  ASSERT(SIZEOF('+s['name']+') == '+str(s['bytes'])+', "section-size")\n' for s in sections)+'  /DISCARD/ : { *(.comment) *(.note*) }\n}\n',encoding='utf-8')
 (ROOT/'address-witness.ld').write_text('/* ADDRESS-WITNESS ONLY: these numeric bindings are NOT implementations. */\n'+''.join(n+' = '+hex(m['originalVA'])+';\n' for n,m in sorted(external.items())),encoding='utf-8')
 plan=dict(schema='ID2966-native-materialized-callback-plan-v1',source_firmware_sha256=SHA(b),CFG_review_sha256=SHA((ROOT/'cfg-review.json').read_bytes()),sections=sections,defined_symbols=symbols,relocations=relocs,local_labels=[dict(name=n,originalVA=v) for v,n in sorted(labels.items())],expected_undefined_symbols=external,allocated_bytes=1812,section_count=7,PCREL_pair_count=len(e['PCREL_pairs']),total_direct_control_relocations=len(relocs)-2*len(e['PCREL_pairs']),overlap_with_existing_native_sections=False,baseline_receipt_sha256=e['baseline_receipt_sha256'],caller_address_witnesses=e['caller_address_witnesses'],dynamic_pointer_obligations=dict(prior_unknown_pointer_obligations_preserved=True,new_captured_sites=e['indirect_sites'],all_actual_pointer_values_unknown=True),GP_RAM_contract=dict(required_GP=0x20004000,parent_carrier='__tsl9v4160_ram[35160]',new_RAM_allocated=False,sites=e['GP_relative_sites'],conditional_reset_initializer_only_not_runtime_values=True),source_C_ABI_proved=False,logical_vector_extent_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
 (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(generated=True,bytes=1812,sections=7,relocations=len(relocs),direct_control=plan['total_direct_control_relocations'],standalone_UND=len(external),RAM_UND=[n for n in external if n.startswith('__tsl9v4160_data_')],opaque_UND=[n for n in external if n.startswith('__tsl9v4160_address_')],no_ABS_providers=True)))

if __name__=='__main__':main()
