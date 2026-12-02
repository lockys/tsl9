"""Generate only proved instruction bodies; no target execution or providers."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
TYPES={'R_RISCV_BRANCH':16,'R_RISCV_JAL':17,'R_RISCV_PCREL_HI20':23,'R_RISCV_PCREL_LO12_I':24,'R_RISCV_RVC_BRANCH':44,'R_RISCV_RVC_JUMP':45}


def cj(h):return SX(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)


def main():
 evidence=json.loads((ROOT/'cfg-review.json').read_text());b=Path(evidence['source']['path']).read_bytes();assert SHA(b)==evidence['source']['sha256']
 assert evidence['physical_captured_bytes']==366 and not evidence['overlap_bytes']
 sections=[];symbols=[];relocations=[];labels={};instructions={};entries={}
 for g in sorted(evidence['graphs'],key=lambda g:g['entry']):
  extent=g['captured_extent'];va=g['entry'];assert extent['original_va']==va and not g['unvisited_bytes_within_extent']
  name='.text.tsl9v4160.callee_'+format(va,'x');function='__tsl9v4160_call_'+format(va,'x')
  section=dict(name=name,originalVA=va,bytes=extent['bytes'],sha256=extent['sha256'],kind='code');sections.append(section)
  symbols.append(dict(name=function,originalVA=va,type='FUNC',elf_type=2,size=extent['bytes'],section=name));entries[va]=function
  for i in g['instructions']:instructions[i['va']]=(section,i);labels[i['va']]='.Lcallee_'+format(i['va'],'08x')
 for left,right in zip(sections,sections[1:]):assert left['originalVA']+left['bytes']<=right['originalVA']
 external={'__tsl9v4160_data_2000c038':dict(originalVA=0x2000c038,role='data_address_only_reference_no_value_or_extent_provider',numeric_binding_is_provider=False)}
 def ref(va):
  if va in entries:return entries[va],va
  assert va in labels,'Unprovided direct target '+hex(va)
  return labels[va],va
 def rel(section,pc,typ,name,va):relocations.append(dict(section=section['name'],originalPC=pc,offset=pc-section['originalVA'],type=typ,type_number=TYPES[typ],target=name,target_originalVA=va,addend=0))
 for pc,(section,i) in sorted(instructions.items()):
  w=int.from_bytes(bytes.fromhex(i['raw_hex']),'little')
  if i['bytes']==4:
   op=w&127
   if op==0x17:
    low=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert low&127==0x13 and ((low>>15)&31)==((w>>7)&31)
    target=(pc+SX(w&0xfffff000,32)+SX(low>>20,12))&0xffffffff;assert target==0x2000c038
    rel(section,pc,'R_RISCV_PCREL_HI20','__tsl9v4160_data_2000c038',target);rel(section,pc+4,'R_RISCV_PCREL_LO12_I',labels[pc],pc)
   elif op==0x6f:
    target=pc+SX(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21);name,va=ref(target);rel(section,pc,'R_RISCV_JAL',name,va)
   elif op==0x63:
    target=pc+SX(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13);name,va=ref(target);rel(section,pc,'R_RISCV_BRANCH',name,va)
  else:
   q=w&3;f3=w>>13
   if q==1 and f3 in [1,5]:
    name,va=ref(pc+cj(w));rel(section,pc,'R_RISCV_RVC_JUMP',name,va)
   elif q==1 and f3 in [6,7]:
    delta=SX(((w>>12)&1)<<8|((w>>10)&3)<<3|((w>>5)&3)<<6|((w>>3)&3)<<1|((w>>2)&1)<<5,9);name,va=ref(pc+delta);rel(section,pc,'R_RISCV_RVC_BRANCH',name,va)
 relocations.sort(key=lambda r:r['originalPC']);assembly=['.option push','.option norelax']
 for section in sections:
  function=entries[section['originalVA']];assembly+=['.section '+section['name']+',"ax",@progbits','.balign 2','.globl '+function,'.type '+function+',@function',function+':']
  for pc,(s,i) in sorted(instructions.items()):
   if s!=section:continue
   w=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');assembly+=[labels[pc]+':',('.4byte ' if i['bytes']==4 else '.2byte ')+hex(w)+' # sourceVA'+format(pc,'x')]
   for r in [r for r in relocations if r['originalPC']==pc]:assembly.append('.reloc '+labels[pc]+', '+r['type']+', '+r['target'])
  assembly.append('.size '+function+','+str(section['bytes']))
 assembly.append('.option pop');src=ROOT/'src';src.mkdir(exist_ok=True)
 (src/'callee_native.c').write_text('#include "callee_native.h"\n/* Original instruction-faithful ID2966 bodies; no recovered C ABI claim. */\n__asm__(\n'+'\n'.join('    '+json.dumps(line+'\n') for line in assembly)+'\n);\n',encoding='utf-8')
 (src/'callee_native.h').write_text('#ifndef TSL9_V4160_CALLEE_NATIVE_H\n#define TSL9_V4160_CALLEE_NATIVE_H\n/* FUNC assembly entry labels and exact extents are listed in plan.json.\n * No unproved C prototypes, ROM callback targets, or data values are declared. */\n#endif\n',encoding='utf-8')
 (ROOT/'component.ld').write_text('ENTRY(__tsl9v4160_call_81b0)\nSECTIONS {\n'+''.join('  '+s['name']+' '+hex(s['originalVA'])+' : { KEEP(*('+s['name']+')) }\n  ASSERT(SIZEOF('+s['name']+') == '+str(s['bytes'])+', "section-size")\n' for s in sections)+'  /DISCARD/ : { *(.comment) *(.note*) }\n}\n',encoding='utf-8')
 (ROOT/'address-witness.ld').write_text('/* Numeric address witness only. Does not supply data bytes/storage/provider. */\n__tsl9v4160_data_2000c038 = 0x2000c038;\n',encoding='utf-8')
 plan=dict(schema='ID2966-native-callee-plan-v1',source_firmware_sha256=SHA(b),CFG_review_sha256=SHA((ROOT/'cfg-review.json').read_bytes()),sections=sections,defined_symbols=symbols,relocations=relocations,local_labels=[dict(name=name,originalVA=va) for va,name in sorted(labels.items())],expected_undefined_symbols=external,
   allocated_bytes=366,section_count=8,additional_tiny_leaf=evidence['additional_proved_tiny_leaf'],parent_GP_RAM_contract=dict(gp_address=0x20004000,RAM_carrier='__tsl9v4160_ram[35160]',new_RAM_allocated=False,data_alias_binding_provided_here=False),
   dynamic_pointer_obligations=dict(prior_platform_pointer_obligations_still_unknown=True,indirect_calls=evidence['indirect_calls'],ROM_call_table_slot_numeric_address=0x4007c,ROM_table_pointer_value_unknown=True,ROM_table_callback_body_unknown=True,ROM_table_address_is_code_provider=False,data_2000c038_contents_and_semantic_type_unknown=True),
   source_types_or_IRQ_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
 (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(generated=True,allocated_bytes=366,sections=8,relocations=len(relocations),undefined_symbols=1,native_BIN=False)))


if __name__=='__main__':main()
