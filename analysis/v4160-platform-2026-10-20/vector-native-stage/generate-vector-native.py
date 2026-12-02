"""Deterministic instruction-faithful C/C++ source generator, offline only."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent
REVIEW=ROOT.parent/'vector-review/vector-review.json'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
TYPES={'R_RISCV_32':1,'R_RISCV_BRANCH':16,'R_RISCV_JAL':17,'R_RISCV_PCREL_HI20':23,'R_RISCV_PCREL_LO12_I':24,'R_RISCV_PCREL_LO12_S':25,'R_RISCV_HI20':26,'R_RISCV_RVC_BRANCH':44,'R_RISCV_RVC_JUMP':45}


def cj(h):return SX(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)


def main():
 evidence=json.loads(REVIEW.read_text(encoding='utf-8'));b=Path(evidence['source']['path']).read_bytes()
 assert SHA(b)==evidence['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 sections=[];symbols=[];external={};relocs=[];labels={};byentry={};instructions={}
 def section(name,va,size,kind):
  raw=b[va-0x8000:va-0x8000+size];assert len(raw)==size
  row=dict(name=name,originalVA=va,bytes=size,sha256=SHA(raw),kind=kind);sections.append(row);return row
 def symbol(name,va,size,typ,sec):
  symbols.append(dict(name=name,originalVA=va,size=size,type=typ,elf_type={'NOTYPE':0,'OBJECT':1,'FUNC':2}[typ],section=sec))
  if typ=='FUNC':byentry[va]=name
 def code(name,va,size,public):
  s=section(name,va,size,'code');symbol(public,va,size,'FUNC',name);off=0
  while off<size:
   h=struct.unpack_from('<H',b,va-0x8000+off)[0];width=4 if h&3==3 else 2
   instructions[va+off]=(s,width,int.from_bytes(b[va-0x8000+off:va-0x8000+off+width],'little'));labels[va+off]='.Lvec_'+format(va+off,'08x');off+=width
  assert off==size
  return s
 code('.text.tsl9v4160.image_entry',0x8000,4,'__tsl9v4160_image_entry')
 view=section('.rodata.tsl9v4160.vector_capture',0x8038,328,'captured_view')
 symbol('tsl9v4160_vector_captured_view',0x8038,328,'OBJECT',view['name'])
 symbol('__tsl9v4160_vector_base',0x8038,0,'NOTYPE',view['name'])
 for h in evidence['handlers']:
  va=h['entry'];size=h['captured_extent']['bytes'];assert h['unvisited_bytes_within_extent']==0
  code('.text.tsl9v4160.handler_'+format(va,'x'),va,size,'__tsl9v4160_handler_'+format(va,'x'))
 pool=section('.text.tsl9v4160.vector_loop_pool',0x18638,114,'code')
 symbol('tsl9v4160_vector_loop_pool',0x18638,0,'NOTYPE',pool['name'])
 for va in range(0x18638,0x186aa,2):
  symbol('tsl9v4160_loop_'+format(va,'x'),va,2,'FUNC',pool['name']);instructions[va]=(pool,2,0xa001);labels[va]='.Lvec_'+format(va,'08x')
 for va,size,name in [(0x18734,4,'tsl9v4160_mret_18734'),(0x18738,4,'tsl9v4160_vector_mret_18738'),(0x1873c,2,'tsl9v4160_default_loop_1873c'),(0x1873e,12,'tsl9v4160_ram4_wrapper_1873e')]:
  code('.text.tsl9v4160.stub_'+format(va,'x'),va,size,name)
 for va in [0x20000000,0x20000004,0x20000008]:symbol('__tsl9v4160_ram'+str(va-0x20000000)+'_address',va,0,'NOTYPE','ABS')
 def reference(va,role='code'):
  if va in byentry:return byentry[va],va
  if va in labels:return labels[va],va
  name='tsl9v4160_reset' if va==0x186aa else '__tsl9v4160_'+('data_' if role=='data' else 'call_')+format(va,'x')
  row=dict(originalVA=va,role='data_address_no_storage_or_extent_provider' if role=='data' else 'unimplemented_direct_code_entry',numeric_binding_is_provider=False)
  assert name not in external or external[name]==row;external[name]=row
  return name,va
 def relocation(sec,pc,typ,target,targetva,add=0):
  relocs.append(dict(section=sec['name'],originalPC=pc,offset=pc-sec['originalVA'],type=typ,type_number=TYPES[typ],target=target,target_originalVA=targetva,addend=add))
 low_sites=set();data_pairs=[];fixed_gp=[];indirect=[]
 for pc,(s,width,w) in sorted(instructions.items()):
  if width==4 and w&127==0x17:
   low=struct.unpack_from('<I',b,pc+4-0x8000)[0];op=low&127;assert op in [0x13,0x03,0x23] and ((low>>15)&31)==((w>>7)&31)
   imm=(((low>>25)<<5)|((low>>7)&31)) if op==0x23 else low>>20
   targetva=(pc+SX(w&0xfffff000,32)+SX(imm,12))&0xffffffff;target,_=reference(targetva,'data')
   relocation(s,pc,'R_RISCV_PCREL_HI20',target,targetva)
   relocation(s,pc+4,'R_RISCV_PCREL_LO12_S' if op==0x23 else 'R_RISCV_PCREL_LO12_I',labels[pc],pc)
   low_sites.add(pc+4);data_pairs.append(dict(highPC=pc,lowPC=pc+4,target_originalVA=targetva,low_format='S' if op==0x23 else 'I'))
 for pc,(s,width,w) in sorted(instructions.items()):
  if width==4:
   op=w&127
   if op==0x6f:
    delta=SX(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21);target,targetva=reference(pc+delta);relocation(s,pc,'R_RISCV_JAL',target,targetva)
   elif op==0x63:
    delta=SX(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13);target,targetva=reference(pc+delta);relocation(s,pc,'R_RISCV_BRANCH',target,targetva)
   elif pc==0x1873e:
    assert w==0x200007b7;relocation(s,pc,'R_RISCV_HI20','__tsl9v4160_ram0_address',0x20000000)
   if op in [0x13,0x03,0x23] and (w>>15)&31==3:
    imm=(((w>>25)<<5)|((w>>7)&31)) if op==0x23 else w>>20
    fixed_gp.append(dict(originalPC=pc,instruction_bytes=4,gp_displacement=SX(imm,12),original_address=(0x20004000+SX(imm,12))&0xffffffff))
   if op==0x67:indirect.append(dict(originalPC=pc,raw_hex=w.to_bytes(4,'little').hex(),runtime_target_unknown=True))
  else:
   q=w&3;f3=w>>13
   if q==1 and f3 in [1,5]:
    target,targetva=reference(pc+cj(w));relocation(s,pc,'R_RISCV_RVC_JUMP',target,targetva)
   elif q==1 and f3 in [6,7]:
    delta=SX(((w>>12)&1)<<8|((w>>10)&3)<<3|((w>>5)&3)<<6|((w>>3)&3)<<1|((w>>2)&1)<<5,9);target,targetva=reference(pc+delta);relocation(s,pc,'R_RISCV_RVC_BRANCH',target,targetva)
   if q==2 and f3==4 and ((w>>2)&31)==0 and (w>>7)&31:indirect.append(dict(originalPC=pc,raw_hex=w.to_bytes(2,'little').hex(),runtime_target_unknown=True))
 for row in evidence['table']:
  pc=row['slot_va'];labels[pc]='.Lvec_'+format(pc,'08x');value=row['original_word']
  if value:
   if 0x18638<=value<0x186aa:target,targetva,add='tsl9v4160_vector_loop_pool',0x18638,value-0x18638
   else:target,targetva=reference(value);add=0
   relocation(view,pc,'R_RISCV_32',target,targetva,add)
 assert len(external)==15 and len(data_pairs)==18 and sum(s['bytes'] for s in sections)==1278
 sections.sort(key=lambda s:s['originalVA']);symbols.sort(key=lambda s:(s['originalVA'],s['name']));relocs.sort(key=lambda r:r['originalPC'])
 for l,r in zip(sections,sections[1:]):assert l['originalVA']+l['bytes']<=r['originalVA']
 assembly=['.option push','.option norelax']
 for s in sections:
  assembly+=['.section '+s['name']+',"'+('a' if s['kind']=='captured_view' else 'ax')+'",@progbits','.balign '+('4' if s['kind']=='captured_view' else '2')]
  start,end=s['originalVA'],s['originalVA']+s['bytes'];pc=start
  while pc<end:
   for sym in [x for x in symbols if x['section']==s['name'] and x['originalVA']==pc]:assembly+=['.globl '+sym['name'],'.type '+sym['name']+',@'+{'FUNC':'function','OBJECT':'object','NOTYPE':'notype'}[sym['type']],sym['name']+':']
   assembly.append(labels[pc]+':')
   if s['kind']=='captured_view':width=4;w=struct.unpack_from('<I',b,pc-0x8000)[0]
   else:_,width,w=instructions[pc]
   assembly.append(('.4byte ' if width==4 else '.2byte ')+hex(w)+' # sourceVA'+format(pc,'x'))
   for rel in [r for r in relocs if r['originalPC']==pc]:assembly.append('.reloc '+labels[pc]+', '+rel['type']+', '+rel['target']+('+'+str(rel['addend']) if rel['addend'] else ''))
   pc+=width
  for sym in [x for x in symbols if x['section']==s['name']]:assembly.append('.size '+sym['name']+','+str(sym['size']))
 for sym in [x for x in symbols if x['section']=='ABS']:assembly+=['.globl '+sym['name'],'.set '+sym['name']+','+hex(sym['originalVA']),'.type '+sym['name']+',@notype','.size '+sym['name']+',0']
 assembly.append('.option pop')
 body='#include "vector_native.h"\n/* ID2966 instruction-faithful component. Captured view is NOT a hardware IRQ count. */\n__asm__(\n'+'\n'.join('    '+json.dumps(line+'\n') for line in assembly)+'\n);\n'
 (ROOT/'vector_native.c').write_text(body,encoding='utf-8')
 header='#ifndef TSL9_V4160_VECTOR_NATIVE_H\n#define TSL9_V4160_VECTOR_NATIVE_H\n#include <stdint.h>\n#ifdef __cplusplus\nextern "C" {\n#endif\n/* 82 captured words; logical vector extent and IRQ ABI remain unknown. */\nextern const uint32_t tsl9v4160_vector_captured_view[82];\n/* __tsl9v4160_vector_base is a size0 NOTYPE linker address, not a second object.\n * FUNC symbols are assembly entry labels only. No C-callable ISR prototypes\n * are declared because their calling/interrupt ABI has not been proved. */\n#ifdef __cplusplus\n}\n#endif\n#endif\n'
 (ROOT/'vector_native.h').write_text(header,encoding='utf-8')
 script='ENTRY(__tsl9v4160_image_entry)\nSECTIONS {\n'+''.join('  '+s['name']+' '+hex(s['originalVA'])+' : { KEEP(*('+s['name']+')) }\n  ASSERT(SIZEOF('+s['name']+') == '+str(s['bytes'])+', "section-size")\n' for s in sections)+'  /DISCARD/ : { *(.comment) *(.note*) }\n}\nASSERT((__tsl9v4160_ram0_address & 0xfff) == 0, "RAM0 page alignment")\n'
 (ROOT/'component.ld').write_text(script,encoding='utf-8')
 witness='/* ADDRESS-WITNESS ONLY: numeric addresses are NOT implementation providers. */\n'+''.join(name+' = '+hex(meta['originalVA'])+';\n' for name,meta in sorted(external.items()))
 (ROOT/'address-witness.ld').write_text(witness,encoding='utf-8')
 plan=dict(schema='ID2966-native-vector-plan-v1',source_firmware_sha256=SHA(b),vector_review_sha256=SHA(REVIEW.read_bytes()),sections=sections,defined_symbols=symbols,relocations=relocs,local_labels=[dict(name=label,originalVA=va) for va,label in sorted(labels.items())],expected_undefined_symbols=external,PCREL_pairs=data_pairs,
   allocated_bytes=1278,section_count=13,captured_object_bytes=328,vector_base_symbol='__tsl9v4160_vector_base',vector_base_is_size0_NOTYPE=True,logical_vector_extent_proved=False,IRQ_ABI_proved=False,
   fixed_GP_contract=dict(required_gp_address=0x20004000,parent_carrier='__tsl9v4160_ram[35160]',additional_RAM_allocated=False,gp_relative_sites=fixed_gp),
   dynamic_pointer_obligations=dict(indirect_instruction_sites=indirect,RAM0_4_8_contents_unknown=True,RAM4_callback_address=0x20000004,context_wrapper_callback_pointer=0x20004180,target_bodies_not_supplied=True),
   high_level_IRQ_source_recovered=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
 (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(generated=True,allocated_bytes=1278,sections=13,relocations=len(relocs),undefined_symbols=len(external),native_BIN=False)))


if __name__=='__main__':main()
