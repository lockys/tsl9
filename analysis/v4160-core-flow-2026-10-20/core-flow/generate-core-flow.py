"""Deterministic source generator for three bounded ID2966 core bodies."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
TYPES={'R_RISCV_JAL':17,'R_RISCV_BRANCH':16,'R_RISCV_RVC_JUMP':45,'R_RISCV_RVC_BRANCH':44,'R_RISCV_PCREL_HI20':23,'R_RISCV_PCREL_LO12_I':24}


def cj(h):return SX(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)


def main():
 evidence=json.loads((ROOT/'cfg-review.json').read_text());b=Path(evidence['source']['path']).read_bytes();assert SHA(b)==evidence['source']['sha256']
 assert evidence['total_captured_bytes']==194 and not evidence['overlaps_with_baseline']
 sections=[];symbols=[];instructions={};labels={};entries={};external={};relocs=[]
 for g in sorted(evidence['graphs'],key=lambda g:g['entry']):
  e=g['captured_extent'];va=g['entry'];name='.text.tsl9v4160.core_flow_'+format(va,'x');func='__tsl9v4160_call_'+format(va,'x')
  s=dict(name=name,originalVA=va,bytes=e['bytes'],sha256=e['sha256'],kind='code');sections.append(s)
  symbols.append(dict(name=func,originalVA=va,type='FUNC',elf_type=2,size=e['bytes'],section=name));entries[va]=func
  for i in g['instructions']:instructions[i['va']]=(s,i);labels[i['va']]='.Lcore_'+format(i['va'],'08x')
 def ref(va,role='unimplemented_direct_code_entry'):
  if va in entries:return entries[va],va
  if va in labels:return labels[va],va
  name='__tsl9v4160_'+('data_' if role.startswith('data_') else 'call_')+format(va,'x')
  meta=dict(originalVA=va,role=role,numeric_binding_is_provider=False)
  assert name not in external or external[name]==meta;external[name]=meta;return name,va
 def add(s,pc,typ,target,va):relocs.append(dict(section=s['name'],originalPC=pc,offset=pc-s['originalVA'],type=typ,type_number=TYPES[typ],target=target,target_originalVA=va,addend=0))
 for pc,(s,i) in sorted(instructions.items()):
  w=int.from_bytes(bytes.fromhex(i['raw_hex']),'little')
  if i['bytes']==4:
   op=w&127
   if op==0x17:
    lo=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert lo&127==0x13 and (lo>>15)&31==(w>>7)&31
    target=(pc+SX(w&0xfffff000,32)+SX(lo>>20,12))&0xffffffff
    role='data_address_only_reference_no_storage_or_value_provider' if target==0x2000c8ac else 'materialized_code_entry_address_no_body_provider'
    assert target in [0x2000c8ac,0x176f8,0x178f8];name,va=ref(target,role)
    add(s,pc,'R_RISCV_PCREL_HI20',name,va);add(s,pc+4,'R_RISCV_PCREL_LO12_I',labels[pc],pc)
   elif op==0x6f:
    target=pc+SX(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21);name,va=ref(target);add(s,pc,'R_RISCV_JAL',name,va)
   elif op==0x63:
    target=pc+SX(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13);name,va=ref(target);add(s,pc,'R_RISCV_BRANCH',name,va)
  else:
   q=w&3;f3=w>>13
   if q==1 and f3 in [1,5]:
    name,va=ref(pc+cj(w));add(s,pc,'R_RISCV_RVC_JUMP',name,va)
   elif q==1 and f3 in [6,7]:
    delta=SX(((w>>12)&1)<<8|((w>>10)&3)<<3|((w>>5)&3)<<6|((w>>3)&3)<<1|((w>>2)&1)<<5,9);name,va=ref(pc+delta);add(s,pc,'R_RISCV_RVC_BRANCH',name,va)
 assert len(external)==22 and len(relocs)==27
 relocs.sort(key=lambda r:r['originalPC']);asm=['.option push','.option norelax']
 for s in sections:
  func=entries[s['originalVA']];asm+=['.section '+s['name']+',"ax",@progbits','.balign 2','.globl '+func,'.type '+func+',@function',func+':']
  for pc,(section,i) in sorted(instructions.items()):
   if section!=s:continue
   value=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');asm+=[labels[pc]+':',('.4byte ' if i['bytes']==4 else '.2byte ')+hex(value)+' # sourceVA'+format(pc,'x')]
   for r in [r for r in relocs if r['originalPC']==pc]:asm.append('.reloc '+labels[pc]+', '+r['type']+', '+r['target'])
  asm.append('.size '+func+','+str(s['bytes']))
 asm.append('.option pop');src=ROOT/'src';src.mkdir(exist_ok=True)
 (src/'core_flow_native.c').write_text('#include "core_flow_native.h"\n/* Original ID2966 instructions. No recovered high-level ABI or hardware claim. */\n__asm__(\n'+'\n'.join('    '+json.dumps(s+'\n') for s in asm)+'\n);\n',encoding='utf-8')
 (src/'core_flow_native.h').write_text('#ifndef TSL9_V4160_CORE_FLOW_NATIVE_H\n#define TSL9_V4160_CORE_FLOW_NATIVE_H\n/* Exact assembly entry labels/sections are in plan.json.\n * No unproved C-callable prototypes or runtime pointer values are declared. */\n#endif\n',encoding='utf-8')
 (ROOT/'component.ld').write_text('ENTRY(__tsl9v4160_call_9250)\nSECTIONS {\n'+''.join('  '+s['name']+' '+hex(s['originalVA'])+' : { KEEP(*('+s['name']+')) }\n  ASSERT(SIZEOF('+s['name']+') == '+str(s['bytes'])+', "section-size")\n' for s in sections)+'  /DISCARD/ : { *(.comment) *(.note*) }\n}\n',encoding='utf-8')
 (ROOT/'address-witness.ld').write_text('/* ADDRESS-WITNESS ONLY. Numeric address bindings are NOT implementations. */\n'+''.join(n+' = '+hex(m['originalVA'])+';\n' for n,m in sorted(external.items())),encoding='utf-8')
 pointers=[dict(callsite=0x819c,loadPC=0x8198,pointer_slot_numeric_address=0x20000000,kind='RAM0 pointer',return_address=0x819e,argument_sources='not reinitialized here; runtime register values unknown'),
  dict(callsite=0x17c0a,loadPC=0x17bfe,pointer_slot_numeric_address=0x40048,kind='resident ROM table pointer',return_address=0x17c0c,a0=dict(numeric_address=0x20004178,source='GP+376 at17C06'),a1=dict(literal=0,sourcePC=0x17c04),a2=dict(literal=3,sourcePC=0x17c02)),
  dict(callsite=0x17c1c,loadPC=0x17c0c,pointer_slot_numeric_address=0x40048,kind='resident ROM table pointer',return_address=0x17c1e,a0=dict(numeric_address=0x2000c8ac,source='PCREL17C14/17C18'),a1=dict(literal=0,sourcePC=0x17c12),a2=dict(literal=115,sourcePC=0x17c0e)),
  dict(callsite=0x17c2a,loadPC=0x17c1e,pointer_slot_numeric_address=0x40080,kind='resident ROM table pointer',return_address=0x17c2c,a0=dict(materialized_code_entry_address=0x176f8,source='PCREL17C22/17C26'),other_argument_values='Not reinitialized here; prior callback ABI/register effects unproved')]
 for p in pointers:p.update(pointer_value_unknown=True,target_body_unknown=True,target_ABI_unproved=True,literal_address_is_code_provider=False)
 pointees=[]
 for va in [0x176f8,0x178f8]:pointees.append(dict(originalVA=va,body_supplied=False,semantic_type='code-entry-looking materialized address; full CFG and ABI unproved',first32bytes_sha256=SHA(b[va-0x8000:va-0x8000+32]),not_descriptor_constant=True))
 plan=dict(schema='ID2966-native-core-flow-plan-v1',source_firmware_sha256=SHA(b),CFG_review_sha256=SHA((ROOT/'cfg-review.json').read_bytes()),sections=sections,defined_symbols=symbols,relocations=relocs,local_labels=[dict(name=n,originalVA=v) for v,n in sorted(labels.items())],expected_undefined_symbols=external,
  allocated_bytes=194,section_count=3,base106B_direct_control_relocations=18,total_direct_control_relocations=21,PCREL_pair_count=3,overlap_with_existing_native_sections=False,baseline_native_evidence_sha256=evidence['baseline_native_evidence_sha256'],bounded_tail=evidence['bounded_tail'],
  dynamic_pointer_obligations=dict(prior_unknown_pointer_obligations_preserved=True,per_site=pointers,expected_s0_resident_table_base=0x40000,ROM_callback_register_preservation_unproved=True),
  materialized_code_address_obligations=pointees,direct_call_argument_witnesses=[dict(callsite=0x17c38,target=0x90b0,a0_address=0x178f8,source='PCREL17C30/17C34',argument_semantics='unknown; not a descriptor provider'),dict(callsite=0x17c40,target=0x1798a,a0_literal=1,a1_literal=0)],
  GP_RAM_contract=dict(required_GP=0x20004000,parent_carrier='__tsl9v4160_ram[35160]',new_RAM_allocated=False,sites=evidence['GP_relative_sites'],RAM_C8AC_storage_not_supplied=True,ROM_memory_operation_semantics_unknown=True,observed_a2_115_is_not_proved_callee_access_extent=True),
  source_types_or_IRQ_ABI_proved=False,logical_vector_extent_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
 (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(generated=True,bytes=194,sections=3,relocations=27,standalone_UND=22,no_ABS_providers=True)))


if __name__=='__main__':main()
