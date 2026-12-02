"""Native RV32 storage/semantic-relocation emitter; no firmware execution.

Inputs are sealed source proofs and actual existing providers, never an old
module/spec transplant. --check recomputes outputs without writing.
"""
import argparse,hashlib,importlib.util,json,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
SCOPE=HERE.parent
W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT=ROOT/'build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
MASK={17:0xfffff000,16:0xfe000f80,23:0xfffff000,24:0xfff00000,25:0xfe000f80,45:0x1ffc,44:0x1c7c}
TYPES={17:'R_RISCV_JAL',16:'R_RISCV_BRANCH',23:'R_RISCV_PCREL_HI20',24:'R_RISCV_PCREL_LO12_I',25:'R_RISCV_PCREL_LO12_S',45:'R_RISCV_RVC_JUMP',44:'R_RISCV_RVC_BRANCH'}
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_bytes())
sx=lambda n,b:n-(1<<b)if n&(1<<(b-1))else n
def need(v,m):
 if not v:raise AssertionError(m)
def rel(p):return p.resolve().relative_to(W).as_posix()
def pin(p):return dict(path=rel(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
def checked_proofs():
 cfg=read(HERE/'proof-pins.json');rows=[];values={}
 for item in cfg['proofs']:
  root=SCOPE/item['scope'];p=root/item['ledger'];sealpath=root/item['seal']
  need(sha(p.read_bytes())==item['ledger_sha256'] and sha(sealpath.read_bytes())==item['sha256'],'Exact frozen proof and terminal metadata')
  seal=read(sealpath);need(seal['passed'],'Upstream evidence passed')
  for member in seal['members']:
   mp=(root/member['path']).resolve();need(mp.is_relative_to(root.resolve()) and mp.stat().st_size==member['bytes'] and sha(mp.read_bytes())==member['sha256'],'Full upstream proof members')
  need(any(m['path']==item['ledger'] and m['sha256']==item['ledger_sha256'] for m in seal['members']),'Core ledger belongs to terminal proof')
  values[item['scope']]=read(p);rows.append(dict(scope=item['scope'],seal=item['seal'],sha256=item['sha256'],ledger=item['ledger'],ledger_sha256=item['ledger_sha256']))
 need(set(values)=={'gap-code','initializer-consumers'},'Only the two admitted proof scopes, no GATT-window integration')
 return values,rows
def build():
 proof,proofrows=checked_proofs();gap=proof['gap-code'];init=proof['initializer-consumers']
 raw=FW.read_bytes();prior=read(RECEIPT)
 need(sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Original firmware')
 need(sha(RECEIPT.read_bytes())=='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45','Actual651 baseline')
 need(sha(READER.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Independent ELF reader')
 spec=importlib.util.spec_from_file_location('reachable_elf_reader',READER);em=importlib.util.module_from_spec(spec);spec.loader.exec_module(em)
 baseline_op=Path(prior['modes']['c']['integrated_object']);need(sha(baseline_op.read_bytes())==prior['modes']['c']['integrated_sha256'],'Actual baseline object')
 elf=em.ELF32(baseline_op);alloc=prior['allocations'];need(len(alloc)==651 and len(elf.relocations)==8107 and len(elf.und())==23,'Actual baseline counts')
 ins={x['addr']:dict(va=x['addr'],bytes=x['size'],raw_hex=x['bytes'],disassembly=x['opcode'],flow=x['flow'],successors=x['successors'])for x in gap['instructions']}
 need(len(ins)==len(gap['instructions'])==gap['counts']['instructions'],'Unique proof instruction starts')
 sections=[];defined=[];owners={};labels={pc:'.Ltsl9_reachable_'+format(pc,'x')for pc in ins}
 entries={r['entry']:'__tsl9v4160_reachable_code_'+format(r['entry'],'x')for r in gap['roots']}
 for root in sorted(gap['roots'],key=lambda x:x['entry']):
  start,end=root['entry'],root['end_exclusive'];data=raw[start-0x8000:end-0x8000]
  need(len(data)==root['bytes'] and sha(data)==root['sha256'],'Frozen physical source unit')
  need(not any(start<a['originalVA']+a['bytes'] and a['originalVA']<end for a in alloc.values()),'No duplicate old code storage')
  name='.text.tsl9v4160.reachable_code_'+format(start,'x')
  section=dict(name=name,originalVA=start,bytes=end-start,kind='code',flags=6,alignment=2,sha256=sha(data),capture_role='conditional_source_CFG_unit_not_original_C_function_extent')
  pc=start
  while pc<end:
   need(pc in ins and pc not in owners,'Unique complete physical instruction union')
   row=ins[pc];n=4 if raw[pc-0x8000]&3==3 else 2
   need(row['bytes']==n and raw[pc-0x8000:pc-0x8000+n].hex()==row['raw_hex'],'Exact proof/source instruction width and bytes')
   owners[pc]=section;pc+=n
  need(pc==end,'Exact unit endpoint')
  sections.append(section);defined.append(dict(name=entries[start],originalVA=start,elf_type=0,size=0,section=name,role='private_conditional_code_entry_address_no_C_ABI'))
 need(set(owners)==set(ins),'Every instruction has one section owner')
 ro=init['minimum_RO_storage_proposal'];need((ro['originalVA'],ro['bytes'],ro['raw_hex'])==(0x1ab44,2,'f1ff') and ro['canonical_UND_closure'] is False,'Only admitted conditional u16 source window')
 need(not ro['existing_allocations_overlap'],'No old sourceview overlap')
 rn='.rodata.tsl9v4160.reachable_observed_u16_1ab44';rsym='__tsl9v4160_reachable_observed_u16_1ab44'
 sections.append(dict(name=rn,originalVA=0x1ab44,bytes=2,kind='RO',flags=2,alignment=1,sha256=sha(bytes.fromhex('f1ff')),pre_relocation_sha256=sha(bytes.fromhex('f1ff')),capture_role='conditional_local_u16_read_sourceview_not_original_object_extent'))
 defined.append(dict(name=rsym,originalVA=0x1ab44,elf_type=1,size=2,section=rn,role='private_observed_two_source_bytes_no_canonical_closure'))
 externals={};interiors=[];relocs=[]
 def boundary(name,va):
  a=alloc[name];pc=a['originalVA'];end=pc+a['bytes'];found=False
  while pc<end:
   if pc==va:found=True
   n=4 if raw[pc-0x8000]&3==3 else 2;need(pc+n<=end,'Existing code source instruction partition');pc+=n
  need(pc==end and found,'Existing direct target has a real original instruction boundary')
 def reference(va,role,record=True):
  if va in ins:return labels[va],va,0
  if va==0x1ab44:return rsym,va,0
  candidates=[]
  for sym in elf.symbols:
   if not sym['name']or sym['binding']!=1 or not 0<sym['index']<0xff00:continue
   sec=elf.sections[sym['index']]
   if sec['name']not in alloc:continue
   a=alloc[sec['name']];base=a['originalVA']+sym['value']
   if not(a['originalVA']<=va<a['originalVA']+a['bytes']):continue
   if role=='direct_control_target'and a['kind']!='code':continue
   if not(0<=sym['value']<=a['bytes']):continue
   # Prefer the actual RAM carrier; otherwise exact point, covering OBJECT,
   # then nearest actual GLOBAL section anchor. Negative offsets are valid
   # only within the same actual allocated section, not an invented object.
   key=(0 if a['kind']=='RAM'and sym['name']=='__tsl9v4160_ram'else 1,
        base!=va,not(sym['size']and base<=va<base+sym['size']),abs(va-base),sym['name'])
   candidates.append((key,sym,sec,a,base))
  need(candidates,'Every external address requires actual original storage/provider: '+hex(va))
  _,sym,sec,a,base=min(candidates,key=lambda x:x[0]);name=sym['name'];addend=va-base
  if role=='direct_control_target':boundary(sec['name'],va)
  meta=dict(originalVA=base,role='existing_actual_section_relative_address_anchor',section=sec['name'],section_offset=sym['value'],elf_type=sym['type'],size=sym['size'],binding=sym['binding'],storage_originalVA=a['originalVA'],storage_bytes=a['bytes'],storage_kind=a['kind'],reference_roles=[],referenced_originalVAs=[],original_ABI_proved=False,canonical_contract_closed=False)
  if not record:return name,base,addend
  if name not in externals:externals[name]=meta
  else:need(all(externals[name][k]==meta[k]for k in ['originalVA','section','section_offset','elf_type','size']),'Consistent actual external identity')
  if role not in externals[name]['reference_roles']:externals[name]['reference_roles'].append(role)
  if va not in externals[name]['referenced_originalVAs']:externals[name]['referenced_originalVAs'].append(va)
  if addend:interiors.append(dict(target_originalVA=va,provider=name,provider_originalVA=base,addend=addend,section=sec['name'],target_section_offset=va-a['originalVA'],target_instruction_boundary_checked=role=='direct_control_target',role=role))
  return name,base,addend
 def add(pc,typ,target,role):
  section=owners[pc];name,base,addend=reference(target,role)
  relocs.append(dict(section=section['name'],offset=pc-section['originalVA'],originalPC=pc,type_number=typ,type=TYPES[typ],target=name,addend=addend,target_originalVA=base,final_original_target=target,role=role))
 controls={x['pc']:x for x in gap['direct_controls']}
 for pc,row in sorted(controls.items()):
  word=int.from_bytes(bytes.fromhex(ins[pc]['raw_hex']),'little');decoded=em.direct(pc,ins[pc]['bytes'],word)
  need(decoded==(row['relocation_type'],row['target']),'Independent source direct decoding')
  add(pc,row['relocation_type'],row['target'],'direct_control_target')
 pairrows=[]
 for pair in gap['normal_PCREL_pairs']:
  pc,lo=pair['HI_PC'],pair['LOW_PC'];need(lo==pc+4 and pc in ins and lo in ins,'Own adjacent low instruction captured')
  high=int.from_bytes(bytes.fromhex(ins[pc]['raw_hex']),'little');low=int.from_bytes(bytes.fromhex(ins[lo]['raw_hex']),'little');op=low&127
  need(ins[pc]['bytes']==4 and ins[lo]['bytes']==4 and high&127==0x17 and op in(3,0x13,0x23)and(low>>15)&31==(high>>7)&31,'Normal source HI/LOW registers/opcodes')
  imm=((low>>25)<<5)|((low>>7)&31)if op==0x23 else low>>20;target=(pc+sx(high&0xfffff000,32)+sx(imm,12))&0xffffffff
  need(target==pair['target'],'Original PCREL target')
  add(pc,23,target,'PC_relative_address_or_load_store')
  section=owners[lo];relocs.append(dict(section=section['name'],offset=lo-section['originalVA'],originalPC=lo,type_number=25 if op==0x23 else 24,type=TYPES[25 if op==0x23 else 24],target=labels[pc],addend=0,target_originalVA=pc,final_original_target=pc,role='own_HI_site_anchor'))
  pairrows.append(dict(HI_PC=pc,LOW_PC=lo,target_originalVA=target,LOW_type_number=25 if op==0x23 else 24))
 need(len(relocs)==gap['counts']['proposed_new_semantic_RELA'],'Every proof direct and HI/LOW occurrence')
 need({pc for pc,i in ins.items()if i['bytes']==4 and int.from_bytes(bytes.fromhex(i['raw_hex']),'little')&127==0x17}=={x['HI_PC']for x in pairrows},'No unrepresented AUIPC')
 relocs.sort(key=lambda x:(x['originalPC'],x['type_number']))
 templates={s['name']:bytearray(raw[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']])for s in sections}
 for row in relocs:
  pc=row['originalPC'];n=ins[pc]['bytes'];data=templates[row['section']];off=row['offset'];v=int.from_bytes(data[off:off+n],'little');data[off:off+n]=(v&~MASK[row['type_number']]).to_bytes(n,'little')
 for s in sections:s['pre_relocation_sha256']=sha(templates[s['name']])
 table=gap['existing_fixed_table'];table_sec=table['owner_section'];ta=alloc[table_sec]
 need(table['word_count']==17 and table['bytes']==68 and ta['originalVA']==0x1a547 and ta['bytes']==191 and table['table_offset_in_owner']==1,'Only existing191B fixed table domain')
 oldsec=elf.bysection[table_sec];need(oldsec['type']==1 and oldsec['flags']==2 and oldsec['data']==raw[0x1a547-0x8000:0x1a606-0x8000]and not any(x['section']==table_sec for x in elf.relocations),'Keep actual old raw table bytes, no duplicate or hidden RELA')
 cases=[]
 for row in table['cases']:
  word=struct.unpack_from('<I',raw,table['table_base']-0x8000+4*row['index'])[0]
  need((table['table_base']+word)&0xffffffff==row['target']and row['target']in ins,'Every fixed word reaches captured instruction')
  cases.append(dict(index=row['index'],target=row['target'],original_u32=word))
 fixed=[dict(originalVA=table['table_base'],bytes=68,section=table_sec,section_offset=1,entries=cases,owner_originalVA=ta['originalVA'],owner_bytes=191,owner_sha256=sha(oldsec['data']),placement_must_remain_original_VA=True,new_table_RELA=0,symbolic_table_closure=False,guard_source_proof_sha256=next(x['ledger_sha256']for x in proofrows if x['scope']=='gap-code'))]
 fallthrough=[]
 for pc,i in ins.items():
  if i['flow']not in('linear','direct_call','unknown_indirect_call'):continue
  nxt=pc+i['bytes']
  if nxt not in ins:
   name,base,addend=reference(nxt,'fixed_originalVA_linear_fallthrough',False)
   fallthrough.append(dict(sourcePC=pc,target_originalVA=nxt,provider=name,provider_originalVA=base,addend=addend,original_VA_layout_required=True))
 asm=['.option push','.option norelax']
 for section in sections:
  code=section['kind']=='code';start=section['originalVA'];name=section['name']
  asm+=['.section '+name+',"'+('ax'if code else'a')+'",@progbits','.balign '+str(section['alignment'])]
  if code:
   entry=entries[start];asm+=['.globl '+entry,'.type '+entry+',@notype',entry+':']
   for pc in sorted(p for p in ins if owners[p]['name']==name):
    row=ins[pc];off=pc-start;v=int.from_bytes(templates[name][off:off+row['bytes']],'little')
    asm+=[labels[pc]+':',('.4byte 'if row['bytes']==4 else'.2byte ')+hex(v)+' # originalVA '+hex(pc)]
    for re in (x for x in relocs if x['originalPC']==pc):asm.append('.reloc '+labels[pc]+','+re['type']+','+re['target']+(' + '+str(re['addend'])if re['addend']else''))
   asm+=['.size '+entry+',0']
  else:asm+=['.globl '+rsym,'.type '+rsym+',@object',rsym+':','.2byte 0xfff1','.size '+rsym+',2']
 asm.append('.option pop')
 header=('#ifndef TSL9_V4160_REACHABLE_CODE_NATIVE_H\n#define TSL9_V4160_REACHABLE_CODE_NATIVE_H\n'
         '/* Private instruction addresses and conditional 2B sourceview only.\n'
         ' * No original C-callable prototype, canonical closure or resident ABI. */\n#endif\n').encode()
 source=('#include "reachable_code_native.h"\n/* Source-proved instruction union and exact semantic relocations.\n'
         ' * Existing 17-word table stays raw in its original 191B carrier.\n'
         ' * 1AB44 view requires the live GP+36 pointer still names that source. */\n__asm__(\n'+
         '\n'.join('    '+json.dumps(line+'\n')for line in asm)+'\n);\n').encode()
 plan=dict(schema='ID2966-reachable-code-plan-v1',source='src/reachable_code_native.c',header='src/reachable_code_native.h',source_sha256=sha(source),header_sha256=sha(header),source_firmware_sha256=sha(raw),baseline_receipt=rel(RECEIPT),baseline_receipt_sha256=sha(RECEIPT.read_bytes()),baseline_object=pin(baseline_op),proofs=proofrows,sections=sections,defined_symbols=defined,relocations=relocs,expected_undefined_symbols=dict(sorted(externals.items())),instructions=[],local_labels=[dict(name=labels[pc],originalVA=pc,section=owners[pc]['name'])for pc in sorted(labels)],PCREL_pairs=pairrows,interior_provider_addends=interiors,existing_original_VA_fixed_tables=fixed,fixed_layout_fallthrough_contracts=fallthrough,code_bytes=sum(s['bytes']for s in sections if s['kind']=='code'),RO_bytes=2,total_semantic_RELA=len(relocs),total_direct_control_relocations=len(controls),PCREL_pair_count=len(pairrows),conditional_u16_source_view=ro,new_canonical_providers=[],canonical_UND_closure=False,source_C_ABI_proved=False,original_VA_layout_required=True,arbitrary_relocation_safe=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,OTA_ready=False)
 plan['instructions']=[dict(i,section=owners[pc]['name'],pre_relocation_hex=templates[owners[pc]['name']][pc-owners[pc]['originalVA']:pc-owners[pc]['originalVA']+i['bytes']].hex())for pc,i in sorted(ins.items())]
 # 110F8 must use the real old 11252 label at section+346, not a fresh alias.
 special=[x for x in interiors if x['target_originalVA']==0x110f8]
 need(special and all(x['provider_originalVA']==0x11252 and x['addend']==-346 and x['target_section_offset']==0 for x in special),'Actual same-section negative anchor expression110F8=11252-346')
 return {'src/reachable_code_native.c':source,'src/reachable_code_native.h':header,'plan.json':(json.dumps(plan,indent=2)+'\n').encode()}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args();outputs=build()
 for name,data in outputs.items():
  p=HERE/name
  if args.check:need(p.read_bytes()==data,'Deterministic source/plan byte replay: '+name)
  else:
   need(not(HERE/'final-audit.json').exists(),'Sealed native scope is immutable');p.parent.mkdir(exist_ok=True);p.write_bytes(data)
 plan=json.loads(outputs['plan.json']);print(json.dumps(dict(passed=True,readonly=args.check,code_bytes=plan['code_bytes'],RO_bytes=plan['RO_bytes'],sections=len(plan['sections']),relocations=plan['total_semantic_RELA'],external_symbols=len(plan['expected_undefined_symbols']))))
if __name__=='__main__':main()

