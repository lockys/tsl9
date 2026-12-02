"""Host-only C/C++ ELF audit. Relative words are expressions, not copied deltas."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,importlib.util,json,re,struct,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
LLVM=Path(r'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('sealed_ELF_parser',PARSER);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)

def inspect(path,plan,source):
 elf=host.ELF(Path(path));assert elf.kind==1
 assert {s['name']for s in elf.sections if s['flags']&2 and s['size']}=={s['name']for s in plan['sections']}
 assert sum(s['size']for s in elf.sections if s['flags']&2 and s['size'])==plan['allocated_bytes']
 for section in plan['sections']:
  actual=elf.names[section['name']];assert actual['type']==1 and actual['addr']==0 and actual['size']==section['bytes']
  original=source[section['originalVA']-0x8000:section['originalVA']-0x8000+section['bytes']]
  assert SHA(original)==section['sha256']
  if section['kind']=='code':assert actual['data']==original and actual['flags']&4
  else:
   assert section['kind']=='RO'and not actual['flags']&4;initial=bytearray(original)
   for expression in plan['relative32_expressions']:
    if expression['section']==section['name']:struct.pack_into('<I',initial,expression['offset'],expression['initial_u32'])
   assert actual['data']==initial and SHA(initial)==section['pre_relocation_sha256']
 for symbol in plan['defined_symbols']:
  actual=elf.symbol[symbol['name']];assert actual['binding']==1 and actual['type']==symbol['elf_type']and actual['size']==symbol['size']
  assert 0<actual['index']<len(elf.sections),'actual captured storage required; ABS is not a provider'
  section=next(s for s in plan['sections']if s['name']==symbol['section'])
  assert elf.sections[actual['index']]['name']==section['name']and actual['value']==symbol['originalVA']-section['originalVA']
 assert not[s for s in elf.symbols if s['binding']==1 and s['index']==0xfff1]
 assert {s['name']for s in elf.symbols if s['binding']==1 and 0<s['index']<len(elf.sections)}=={s['name']for s in plan['defined_symbols']}
 assert {s['name']for s in elf.symbols if s['name']and s['index']==0}==set(plan['expected_undefined_symbols'])
 for row in plan['mixed_external_address_uses']:assert elf.symbol[row['name']]['index']==0 and elf.symbol[row['name']]['type']==row['expected_UND_ELF_type']==0
 for row in plan['existing_code_views']:
  actual=elf.symbol[row['name']];assert actual['index']==0 and actual['type']==0 and actual['size']==0
 # A list/multiset is essential: each relative32 word owns two same-site RELA.
 actual=Counter((r['section'],r['offset'],r['type'],host.normalized(elf,r,plan))for r in elf.relocs)
 expected=Counter((r['section'],r['offset'],r['type_number'],(r['target_originalVA']+r.get('addend',0))&0xffffffff)for r in plan['relocations'])
 assert actual==expected and sum(actual.values())==len(plan['relocations'])
 grouped=defaultdict(list)
 for r in elf.relocs:grouped[r['section'],r['offset']].append(r)
 required={};normal_pairs=[];control_count=0
 for section in [s for s in plan['sections']if s['kind']=='code']:
  raw=source[section['originalVA']-0x8000:section['originalVA']-0x8000+section['bytes']];off=0
  while off<len(raw):
   h=struct.unpack_from('<H',raw,off)[0];width=4 if h&3==3 else 2;pc=section['originalVA']+off;key=(section['name'],off)
   if width==4:
    v=struct.unpack_from('<I',raw,off)[0];op=v&127
    if op==0x17:
     required[key]=23
     low=struct.unpack_from('<I',source,pc+4-0x8000)[0];assert low&127 in[3,0x13,0x23]and(low>>15)&31==(v>>7)&31
     imm=(((low>>25)<<5)|((low>>7)&31))if low&127==0x23 else low>>20
     target=(pc+host.SX(v&0xfffff000,32)+host.SX(imm,12))&0xffffffff
     assert len(grouped[key])==1 and host.normalized(elf,grouped[key][0],plan)==target
     lowsection=next(z for z in plan['sections']if z['kind']=='code'and z['originalVA']<=pc+4<z['originalVA']+z['bytes'])
     lowkey=(lowsection['name'],pc+4-lowsection['originalVA']);required[lowkey]=25 if low&127==0x23 else 24
     assert len(grouped[lowkey])==1 and host.normalized(elf,grouped[lowkey][0],plan)==pc;normal_pairs.append(pc)
    elif op in[0x6f,0x63]:
     required[key]=17 if op==0x6f else 16;control_count+=1
     if op==0x6f:target=pc+host.SX(((v>>31)&1)<<20|((v>>21)&1023)<<1|((v>>20)&1)<<11|((v>>12)&255)<<12,21)
     else:target=pc+host.SX(((v>>31)&1)<<12|((v>>25)&63)<<5|((v>>8)&15)<<1|((v>>7)&1)<<11,13)
     assert len(grouped[key])==1 and host.normalized(elf,grouped[key][0],plan)==target
   elif h&3==1 and h>>13 in[1,5,6,7]:
    control_count+=1
    if h>>13 in[1,5]:delta=host.SX(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12);required[key]=45
    else:delta=host.SX(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9);required[key]=44
    assert len(grouped[key])==1 and host.normalized(elf,grouped[key][0],plan)==pc+delta
   off+=width
  assert off==len(raw)
 for key,typ in required.items():assert len(grouped[key])==1 and grouped[key][0]['type']==typ
 expression_keys=set()
 for expression in plan['relative32_expressions']:
  key=(expression['section'],expression['offset']);assert key not in expression_keys;expression_keys.add(key)
  rows=grouped[key];assert len(rows)==2 and Counter(r['type']for r in rows)==Counter([35,39])
  add=next(r for r in rows if r['type']==35);sub=next(r for r in rows if r['type']==39)
  assert host.normalized(elf,add,plan)==(expression['target_originalVA']+expression['target_addend'])&0xffffffff
  assert host.normalized(elf,sub,plan)==(expression['base_originalVA']+expression['base_addend'])&0xffffffff
  initial=struct.unpack_from('<I',elf.names[key[0]]['data'],key[1])[0];assert initial==expression['initial_u32']==0
  result=(initial+host.normalized(elf,add,plan)-host.normalized(elf,sub,plan))&0xffffffff
  section=next(s for s in plan['sections']if s['name']==key[0]);word=struct.unpack_from('<I',source,section['originalVA']-0x8000+key[1])[0]
  assert result==expression['original_u32']==word
 assert set(grouped)==set(required)|expression_keys
 assert len(normal_pairs)==plan['PCREL_pair_count']and control_count==plan['total_direct_control_relocations']
 return elf

def reject(path,plan,source):
 try:inspect(path,plan,source)
 except (AssertionError,KeyError,StopIteration):return
 raise AssertionError('negative actual ELF accepted: '+str(path))

def main():
 plan=json.loads((ROOT/'plan.json').read_text());cfg=json.loads((ROOT/'cfg-proof.json').read_text());source=Path(cfg['source']['path']).read_bytes()
 assert SHA(source)==plan['source_firmware_sha256']==cfg['source']['sha256']
 assert SHA((ROOT/'cfg-proof.json').read_bytes())==plan['CFG_review_sha256']
 for evidence in cfg['evidence_pins']:assert SHA(Path(evidence['path']).read_bytes())==evidence['sha256']
 assert len([s for s in plan['defined_symbols']if s['elf_type']==2])==cfg['entry_count']
 for name,meta in plan['expected_undefined_symbols'].items():
  if name=='__tsl9v4160_ram':assert meta['role']=='existing_actual_RAM_carrier_address_reference'and meta['originalVA']==0x20004000 and any(p['elf_type']==1 and p['size']==35160 for p in meta['existing_actual_provider_contract'])
  elif name.startswith('__tsl9v4160_existing_code_'):assert meta['role']=='existing_code_section_relative_view_no_storage'
  elif meta['originalVA']>=0x20000000 and any(p['elf_type']==0 and p['size']==0 for p in meta.get('existing_actual_provider_contract',[])):assert meta['role'].startswith('data_address')
 assert all(s['size_role']=='entry_to_shared_physical_fragment_end_not_original_function_extent'for s in plan['defined_symbols']if s['elf_type']==2)
 covered=set()
 for section in plan['sections']:
  region=set(range(section['originalVA'],section['originalVA']+section['bytes']));assert not covered&region;covered|=region
  for old in cfg['existing_allocations'].values():assert max(section['originalVA'],old['originalVA'])>=min(section['originalVA']+section['bytes'],old['originalVA']+old['bytes'])
 code_bytes={at for section in plan['sections']if section['kind']=='code'for at in range(section['originalVA'],section['originalVA']+section['bytes'])}
 instruction_bytes={at for i in cfg['instructions']for at in range(i['va'],i['va']+i['bytes'])}
 assert code_bytes==instruction_bytes
 # Reuse is a required actual old storage contract, not a duplicated new body.
 for row in plan['required_existing_code_storage']:
  basepath=Path(row['baseline_receipt']);assert SHA(basepath.read_bytes())==row['baseline_receipt_sha256']
  old=host.ELF(Path(row['baseline_actual_object']));assert SHA(old.raw)==row['baseline_actual_object_sha256'];section=old.names[row['section']];symbol=old.symbol[row['real_provider']]
  assert section['size']==row['bytes']and section['flags']==6 and section['data']==source[row['originalVA']-0x8000:row['originalVA']-0x8000+row['bytes']]and SHA(section['data'])==row['sha256']
  assert symbol['type']==row['provider_elf_type']==2 and symbol['size']==row['provider_size']==row['bytes'] and symbol['binding']==1 and symbol['value']==row['provider_section_value']==0 and old.sections[symbol['index']]['name']==row['section']
  assert sum(r['section']==row['section']for r in old.relocs)==row['existing_RELA_count']
  assert not any(row['originalVA']<=r['originalPC']<row['originalVA']+row['bytes']for r in plan['relocations'])
  for edge in row['new_to_old_control_edges']:
   actual=[r for r in plan['relocations']if r['originalPC']==edge['sourcePC']];assert len(actual)==1 and actual[0]['target']==row['real_provider']and actual[0]['final_original_target']==edge['targetPC']and not edge['is_fallthrough']
 work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();obj=folder/'direct-frontier-native.o';commands=[]
  def run(args,label,ok=True):
   proc=subprocess.run([str(a)for a in args],cwd=folder,capture_output=True,timeout=60);log=proc.stdout+proc.stderr;(folder/(label+'.log')).write_bytes(log)
   commands.append(dict(argv=[str(a)for a in args],exit=proc.returncode,log_sha256=SHA(log)))
   assert(proc.returncode==0)==ok,(label,log.decode('utf-8','replace'));return log
  flags=[LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32']
  run(flags+['-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/direct_frontier_native.c','-o',obj],'compile')
  elf=inspect(obj,plan,source);strict=folder/'strict-incomplete.elf'
  log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict-final-link',False)
  assert not strict.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(plan['expected_undefined_symbols'])
  witness=folder/'ADDRESS-WITNESS-ONLY.elf'
  run([LLVM/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'numeric-address-witness')
  we=host.ELF(witness)
  for section in plan['sections']:assert we.names[section['name']]['addr']==section['originalVA']and we.names[section['name']]['data']==source[section['originalVA']-0x8000:section['originalVA']-0x8000+section['bytes']]
  negatives=[]
  def record(tag,path,**meta):
   reject(path,plan,source);negatives.append(dict(case=tag,path=str(path),sha256=SHA(path.read_bytes()),**meta))
  for tag,typ in [('drop_control_relocation',17),('PCREL_LOW_addend',24),('relative_SUB_to_NONE',39),('relative_SUB_to_ADD',39),('relative_SUB_addend',39),('relative_ADD_target_addend',35)]:
   row=next(r for r in elf.relocs if r['type']==typ);bad=bytearray(elf.raw);at=row['record_file_offset']
   if tag in['drop_control_relocation','relative_SUB_to_NONE','relative_SUB_to_ADD']:
    info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,(info&~255)|(35 if tag=='relative_SUB_to_ADD'else 0))
   else:struct.pack_into('<i',bad,at+8,row['addend']+1)
   path=folder/(tag+'.negative-fixture');path.write_bytes(bad);record(tag,path)
  # A cancelling extra pair preserves every linked byte, but violates exact multiplicity.
  first=plan['relative32_expressions'][0];carrier=next(s['name']for s in plan['defined_symbols']if s['section']==first['section']and s['elf_type']==1)
  extra=['.pushsection '+first['section']+',"a",@progbits','.reloc '+carrier+',R_RISCV_ADD32,'+first['target_symbol'],'.reloc '+carrier+',R_RISCV_SUB32,'+first['target_symbol'],'.popsection']
  extra_source=folder/'relative-cancelling-pair.c'
  extra_source.write_text((ROOT/'src/direct_frontier_native.c').read_text()+'\n__asm__(\n'+'\n'.join(json.dumps(line+'\n')for line in extra)+'\n);\n')
  extra_obj=folder/'relative-cancelling-pair.o'
  run(flags+['-I',ROOT/'src','-ffreestanding','-x',lang,'-std='+std,'-c',extra_source,'-o',extra_obj],'compile-relative-cancelling-pair')
  extra_elf=host.ELF(extra_obj);same=[r for r in extra_elf.relocs if r['section']==first['section']and r['offset']==first['offset']]
  assert len(same)==4 and Counter(r['type']for r in same)==Counter([35,39,35,39])
  assert all(extra_elf.names[s['name']]['data']==elf.names[s['name']]['data']for s in plan['sections'])
  extra_witness=folder/'relative-cancelling-pair.ADDRESS-WITNESS-ONLY.elf'
  run([LLVM/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',extra_obj,'-o',extra_witness],'link-relative-cancelling-pair')
  extra_final=host.ELF(extra_witness)
  assert all(extra_final.names[s['name']]['data']==we.names[s['name']]['data']for s in plan['sections'])
  record('relative_same_site_cancelling_extra_pair',extra_obj,same_site_RELA_count=4,all_initial_allocated_bytes_unchanged=True,all_linked_allocated_bytes_unchanged=True,linked_witness=str(extra_witness),linked_witness_sha256=SHA(extra_witness.read_bytes()),rejection_gate='exact_normalized_RELA_multiset_including_same_site_multiplicity')
  for tag,word in [('relative_initial_nonzero',1),('relative_raw_delta_double_encode',plan['relative32_expressions'][0]['original_u32'])]:
   row=plan['relative32_expressions'][0];bad=bytearray(elf.raw);struct.pack_into('<I',bad,elf.names[row['section']]['offset']+row['offset'],word)
   path=folder/(tag+'.negative-fixture');path.write_bytes(bad);record(tag,path)
  for section in [row for row in plan['sections']if row['kind']=='RO'and not any(x['section']==row['name']for x in plan['relative32_expressions'])]:
   bad=bytearray(elf.raw);bad[elf.names[section['name']]['offset']]^=1;path=folder/('literal-source-'+format(section['originalVA'],'x')+'-byte.negative-fixture');path.write_bytes(bad)
   record('conditional_literal_source_byte_changed_'+format(section['originalVA'],'x'),path,original_source_VA=section['originalVA'],only_first_carrier_byte_changed=True)
  # A real captured FUNC changed only to SHN_ABS; no substituted numeric body.
  table=next(s for s in elf.sections if s['type']==2)
  defined=next(s for s in plan['defined_symbols']if s['elf_type']==2);original=elf.symbol[defined['name']]
  index=next(k for k,s in enumerate(elf.symbols)if s is original);at=table['offset']+index*16+14
  bad=bytearray(elf.raw);struct.pack_into('<H',bad,at,0xfff1);path=folder/'captured-FUNC-SHN-ABS.negative-fixture';path.write_bytes(bad)
  changed=host.ELF(path).symbol[original['name']];assert changed==dict(original,index=0xfff1)
  assert [i for i,(a,b)in enumerate(zip(elf.raw,bad))if a!=b]==[at,at+1]
  record('captured_FUNC_section_changed_to_ABS',path,original=original,mutated=changed,only_st_shndx_changed=True)
  for alias in [s for s in plan['defined_symbols']if s['elf_type']==0]:
   original=elf.symbol[alias['name']];index=next(k for k,s in enumerate(elf.symbols)if s is original);at=table['offset']+index*16+12
   bad=bytearray(elf.raw);bad[at]=(bad[at]&0xf0)|2;path=folder/(alias['name']+'-FUNC.negative-fixture');path.write_bytes(bad)
   changed=host.ELF(path).symbol[original['name']];assert changed==dict(original,type=2)and sum(a!=b for a,b in zip(elf.raw,bad))==1
   record('original_address_view_type_changed_to_FUNC_'+alias['name'],path,original=original,mutated=changed,only_st_type_changed=True)
  for alias in plan['existing_code_views']:
   original=elf.symbol[alias['name']];assert original['index']==0 and original['type']==0
   index=next(k for k,z in enumerate(elf.symbols)if z is original);at=table['offset']+index*16+12;bad=bytearray(elf.raw);bad[at]=(bad[at]&0xf0)|2
   path=folder/('UND-old-codeview-'+alias['name']+'-FUNC.negative-fixture');path.write_bytes(bad);changed=host.ELF(path).symbol[original['name']]
   assert changed==dict(original,type=2)and sum(a!=b for a,b in zip(elf.raw,bad))==1
   record('existing_code_view_UND_type_changed_to_FUNC_'+alias['name'],path,original=original,mutated=changed,only_st_type_changed=True)
  for alias in plan['mixed_external_address_uses']:
   original=elf.symbol[alias['name']];assert original['index']==0 and original['type']==0
   index=next(k for k,s in enumerate(elf.symbols)if s is original);at=table['offset']+index*16+12;bad=bytearray(elf.raw);bad[at]=(bad[at]&0xf0)|2
   path=folder/('UND-mixed-'+alias['name']+'-FUNC.negative-fixture');path.write_bytes(bad);changed=host.ELF(path).symbol[original['name']]
   assert changed==dict(original,type=2)and sum(a!=b for a,b in zip(elf.raw,bad))==1
   record('mixed_UND_address_type_changed_to_FUNC_'+alias['name'],path,original=original,mutated=changed,only_st_type_changed=True)
  name=next(n for n,m in plan['expected_undefined_symbols'].items()if 'direct_control_target'in m['reference_roles'])
  asm=folder/'missing-callee-ABS.s';asm.write_text('.globl '+name+'\n.type '+name+',@function\n.set '+name+','+hex(plan['expected_undefined_symbols'][name]['originalVA'])+'\n')
  fake=folder/'missing-callee-ABS.o';combined=folder/'missing-callee-ABS-combined.o'
  run(flags+['-x','assembler','-c',asm,'-o',fake],'compile-missing-callee-ABS')
  run([LLVM/'ld.lld.exe','-r',obj,fake,'-o',combined],'link-missing-callee-ABS')
  actual_symbol=host.ELF(combined).symbol[name];assert actual_symbol['index']==0xfff1 and actual_symbol['type']==2
  record('missing_callee_ABS_masquerade',combined,symbol=actual_symbol)
  for oldview in plan.get('existing_code_views',[]):
   tag=oldview['name'];asm=folder/(tag+'-ABS.s')
   asm.write_text('.globl '+tag+'\n.type '+tag+',@notype\n.set '+tag+','+hex(oldview['originalVA'])+'\n')
   fake=folder/(tag+'-ABS.o');combined=folder/(tag+'-ABS-combined.o')
   run(flags+['-x','assembler','-c',asm,'-o',fake],'compile-existing-code-view-ABS-'+tag)
   run([LLVM/'ld.lld.exe','-r',obj,fake,'-o',combined],'link-existing-code-view-ABS-'+tag)
   actual_symbol=host.ELF(combined).symbol[tag];assert actual_symbol['index']==0xfff1 and actual_symbol['type']==0 and actual_symbol['size']==0
   record('existing_code_view_numeric_ABS_masquerade_'+tag,combined,symbol=actual_symbol,actual_old_storage_provider_not_linked=True)
  asm=folder/'unproved-gap-zero.s';asm.write_text('.section .text.unproved_gap_zero,"ax",@progbits\n.byte 0\n')
  zero=folder/'unproved-gap-zero.o';combined=folder/'unproved-gap-zero-combined.o'
  run(flags+['-x','assembler','-c',asm,'-o',zero],'compile-unproved-gap-zero')
  run([LLVM/'ld.lld.exe','-r',obj,zero,'-o',combined],'link-unproved-gap-zero');record('unproved_gap_zero_provider',combined)
  assert len(negatives)==len({r['path']for r in negatives})
  for row in negatives:
   path=Path(row['path']);assert SHA(path.read_bytes())==row['sha256']
   if 'mutated'in row:assert host.ELF(path).symbol[row['original']['name']]==row['mutated']
  counts={name:sum(s['binding']==1 and 0<s['index']<len(elf.sections)and s['type']==typ for s in elf.symbols)for name,typ in[('FUNC',2),('OBJECT',1),('NOTYPE',0)]}
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),allocated_bytes=plan['allocated_bytes'],code_bytes=plan['code_bytes'],RO_bytes=plan['RO_bytes'],defined_symbol_counts=counts,allocation_sections=len(plan['sections']),relocations=len(elf.relocs),relative32_expressions=len(plan['relative32_expressions']),literal_read_domains=len(plan['literal_readonly_views']),undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),numeric_witness_is_firmware=False,negative_fixture_records=negatives,commands=commands)
 assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
 result=dict(schema='ID2966-direct-frontier-and-finite-relative-cases-native-audit-v1',passed=True,source_firmware_sha256=SHA(source),source_files={name:SHA((ROOT/name).read_bytes())for name in['src/direct_frontier_native.c','src/direct_frontier_native.h','plan.json','cfg-proof.json','generate-direct-frontier.py','prepare-proof.py','audit-direct-frontier.py','component.ld','address-witness.ld']},host_parser_sha256=SHA(PARSER.read_bytes()),tools={str(p):SHA(p.read_bytes())for p in[LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,same_site_RELA_preserved_as_list=True,pre_relocation_relative_words_initial_zero=True,all_final_original_bytes_equal=True,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(passed=True,code=plan['code_bytes'],RO=plan['RO_bytes'],sections=len(plan['sections']),relocations=len(plan['relocations']),strict_UND=len(plan['expected_undefined_symbols']),C_CPP_equal=True,receipt=str(work/'verification.json'))))

if __name__=='__main__':main()
