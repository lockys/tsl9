"""C11/C++17 static fragment/semantic-relocation audit; never run target."""
from pathlib import Path
import hashlib,importlib.util,json,re,struct,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
LLVM=Path(r'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True;s=importlib.util.spec_from_file_location('sealed_ELF_parser',PARSER);host=importlib.util.module_from_spec(s);s.loader.exec_module(host)

def inspect(path,plan,source):
 elf=host.ELF(path);assert elf.kind==1
 assert {s['name']for s in elf.sections if s['flags']&2 and s['size']}=={s['name']for s in plan['sections']}
 assert sum(s['size']for s in elf.sections if s['flags']&2 and s['size'])==plan['allocated_bytes']
 for s in plan['sections']:
  actual=elf.names[s['name']];assert actual['type']==1 and actual['addr']==0 and actual['size']==s['bytes']
  assert actual['data']==source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]and SHA(actual['data'])==s['sha256']
 for s in plan['defined_symbols']:
  actual=elf.symbol[s['name']];assert actual['binding']==1 and actual['type']==s['elf_type'] and actual['size']==s['size'] and actual['value']==0
  assert 0<actual['index']<len(elf.sections),'Captured entry FUNC requires actual fragment, never ABS'
  assert elf.sections[actual['index']]['name']==s['section']
 assert not[s for s in elf.symbols if s['binding']==1 and s['index']==0xfff1]
 assert {s['name']for s in elf.symbols if s['name']and s['index']==0}==set(plan['expected_undefined_symbols'])
 rels={(r['section'],r['offset']):r for r in elf.relocs};assert len(rels)==len(elf.relocs)==len(plan['relocations'])
 for r in plan['relocations']:
  actual=rels[(r['section'],r['offset'])];assert actual['type']==r['type_number']and host.normalized(elf,actual,plan)==(r['target_originalVA']+r['addend'])&0xffffffff
 # Independently derive exact required relocation key set from original code.
 required={};normal_pairs=[];self_pcs=[];controls=0
 for s in plan['sections']:
  raw=elf.names[s['name']]['data'];off=0
  while off<len(raw):
   h=struct.unpack_from('<H',raw,off)[0];width=4 if h&3==3 else 2;pc=s['originalVA']+off;key=(s['name'],off)
   if width==4:
    v=struct.unpack_from('<I',raw,off)[0];op=v&127
    if op==0x17:
     required[key]=23
     if pc in[0x8550,0x85ae]:
      assert v==0x297 and host.normalized(elf,rels[key],plan)==pc;self_pcs.append(pc)
     else:
      lo=struct.unpack_from('<I',source,pc+4-0x8000)[0];assert lo&127 in[3,0x13,0x23]and(lo>>15)&31==(v>>7)&31
      imm=(((lo>>25)<<5)|((lo>>7)&31))if lo&127==0x23 else lo>>20;target=(pc+host.SX(v&0xfffff000,32)+host.SX(imm,12))&0xffffffff
      assert host.normalized(elf,rels[key],plan)==target
      low_section=next(z for z in plan['sections']if z['originalVA']<=pc+4<z['originalVA']+z['bytes']);lowkey=(low_section['name'],pc+4-low_section['originalVA']);required[lowkey]=25 if lo&127==0x23 else 24
      assert host.normalized(elf,rels[lowkey],plan)==pc;normal_pairs.append(pc)
    elif op in[0x6f,0x63]:
     required[key]=17 if op==0x6f else 16;controls+=1
     if op==0x6f:target=pc+host.SX(((v>>31)&1)<<20|((v>>21)&1023)<<1|((v>>20)&1)<<11|((v>>12)&255)<<12,21)
     else:target=pc+host.SX(((v>>31)&1)<<12|((v>>25)&63)<<5|((v>>8)&15)<<1|((v>>7)&1)<<11,13)
     assert host.normalized(elf,rels[key],plan)==target
   elif h&3==1 and h>>13 in[1,5,6,7]:
    controls+=1
    if h>>13 in[1,5]:delta=host.SX(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12);required[key]=45
    else:delta=host.SX(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9);required[key]=44
    assert host.normalized(elf,rels[key],plan)==pc+delta
   off+=width
  assert off==len(raw)
 assert set(required)==set(rels)and all(rels[k]['type']==v for k,v in required.items())
 assert len(normal_pairs)==plan['PCREL_pair_count']==15 and not self_pcs and controls==plan['total_direct_control_relocations']==72
 return elf

def main():
 plan=json.loads((ROOT/'plan.json').read_text());cfg=json.loads((ROOT/'cfg-proof.json').read_text());source=Path(cfg['source']['path']).read_bytes();assert SHA(source)==plan['source_firmware_sha256']==cfg['source']['sha256'];assert SHA((ROOT/'cfg-proof.json').read_bytes())==plan['CFG_review_sha256']
 assert SHA(Path(cfg['baseline_receipt']).read_bytes())==cfg['baseline_receipt_sha256']==plan['baseline_receipt_sha256']
 assert plan['allocated_bytes']==2360 and len(plan['sections'])==37 and len(plan['defined_symbols'])==38 and len(plan['relocations'])==102
 assert sum(z['elf_type']==2 for z in plan['defined_symbols'])==37 and sum(z['elf_type']==0 for z in plan['defined_symbols'])==1
 assert len(plan['expected_undefined_symbols'])==len({m['originalVA']for m in plan['expected_undefined_symbols'].values()})==2
 alias=next(z for z in plan['defined_symbols']if z['name']=='__tsl9v4160_address_191c6');helper=next(z for z in plan['defined_symbols']if z['name']=='__tsl9v4160_captured_body_191c6');assert alias['elf_type']==0 and alias['size']==0 and helper['elf_type']==2 and helper['size']==90 and alias['section']==helper['section']and alias['originalVA']==helper['originalVA']==0x191c6
 ram=plan['expected_undefined_symbols']['__tsl9v4160_ram'];assert ram['role']=='existing_actual_RAM_carrier_address_reference'and ram['originalVA']==0x20004000
 assert any(z['elf_type']==1 and z['size']==35160 for z in ram['existing_actual_provider_contract'])
 for name,meta in plan['expected_undefined_symbols'].items():
  if name.startswith('__tsl9v4160_data_'):
   assert meta['role'].startswith('data_address_only_reference_existing_section_relative_view')
   assert any(z['elf_type']==0 and z['size']==0 and z['originalVA']==meta['originalVA']for z in meta['existing_actual_provider_contract'])
 covered=set();expected=set();spans=[]
 for g in cfg['graphs']:
  for i in g['instructions']:expected.update(range(i['va'],i['va']+i['bytes']))
 for s in plan['sections']:
  region=set(range(s['originalVA'],s['originalVA']+s['bytes']));assert not covered&region;covered|=region
  for old in cfg['existing_allocations'].values():assert max(s['originalVA'],old['originalVA'])>=min(s['originalVA']+s['bytes'],old['originalVA']+old['bytes'])
 assert covered==expected and len(covered)==cfg['total_captured_bytes']==plan['allocated_bytes']
 for symbol in [s for s in plan['defined_symbols']if s['elf_type']==2]:
  section=next(s for s in plan['sections']if s['name']==symbol['section']);assert symbol['originalVA']==section['originalVA'] and symbol['size']==section['bytes']and symbol['size_role']=='entry_actual_fragment_only_not_full_original_function_extent'
 assert '__tsl9v4160_ram'not in plan['expected_undefined_symbols']or not plan['expected_undefined_symbols']['__tsl9v4160_ram']['role'].startswith('data_address')
 work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
 for mode,lang,std in[('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();obj=folder/'direct-closure-native.o';commands=[]
  def run(args,label,ok=True):
   p=subprocess.run([str(a)for a in args],cwd=folder,capture_output=True,timeout=60);log=p.stdout+p.stderr;(folder/(label+'.log')).write_bytes(log);commands.append(dict(argv=[str(a)for a in args],exit=p.returncode,log_sha256=SHA(log)));assert(p.returncode==0)==ok,(label,log.decode('utf-8','replace'));return log
  run([LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/direct_closure_native.c','-o',obj],'compile')
  elf=inspect(obj,plan,source);strict=folder/'strict-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict-final-link',False)
  assert not strict.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(plan['expected_undefined_symbols'])
  witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'numeric-address-witness');we=host.ELF(witness)
  assert {s['name']for s in we.sections if s['flags']&2 and s['size']}=={s['name']for s in plan['sections']}
  for s in plan['sections']:assert we.names[s['name']]['addr']==s['originalVA']and we.names[s['name']]['data']==source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
  rejected=[];negative_fixture_records=[]
  for tag,typ in[('drop_control_relocation',16),('PCREL_store_addend',25)]:
   bad=bytearray(elf.raw);r=next(r for r in elf.relocs if r['type']==typ and(tag!='self_PC_HI_addend'or next(s['originalVA']for s in plan['sections']if s['name']==r['section'])+r['offset']==0x8550));at=r['record_file_offset']
   if tag=='drop_control_relocation':info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,info&~255)
   else:struct.pack_into('<i',bad,at+8,r['addend']+4096 if tag=='self_PC_HI_addend'else r['addend']+4)
   fixture=folder/(tag+'.negative-fixture');fixture.write_bytes(bad)
   try:inspect(fixture,plan,source)
   except AssertionError:rejected.append(tag);negative_fixture_records.append(dict(case=tag,path=str(fixture),sha256=SHA(fixture.read_bytes())))
   else:raise AssertionError('Countercase accepted')
  gap_source=folder/'unproved-hole-zero-provider.s';gap_source.write_text('.section .text.unproved_hole_zero_provider,"ax",@progbits\n.byte 0\n');gap_obj=folder/'unproved-hole-zero-provider.o';gap_combined=folder/'unproved-hole-zero-provider-combined.o'
  run([LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-x','assembler','-c',gap_source,'-o',gap_obj],'compile-unproved-hole-zero-provider')
  run([LLVM/'ld.lld.exe','-r',obj,gap_obj,'-o',gap_combined],'link-unproved-hole-zero-provider');gap=host.ELF(gap_combined).names['.text.unproved_hole_zero_provider'];assert gap['flags']&2 and gap['size']==1 and gap['data']==b'\0'
  try:inspect(gap_combined,plan,source)
  except AssertionError:rejected.append('unproved_hole_zero_provider');negative_fixture_records.append(dict(case='unproved_hole_zero_provider',path=str(gap_combined),sha256=SHA(gap_combined.read_bytes())))
  else:raise AssertionError('Unproved zero gap provider accepted')
  name=next(n for n in plan['expected_undefined_symbols']if n.startswith('__tsl9v4160_call_'));numeric=plan['expected_undefined_symbols'][name]['originalVA'];a=folder/'ABS-provider.s';a.write_text('.globl '+name+'\n.type '+name+',@function\n.set '+name+','+hex(numeric)+'\n');abso=folder/'ABS-provider.o';combined=folder/'ABS-provider-combined.o'
  run([LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-x','assembler','-c',a,'-o',abso],'compile-missing-callee-ABS');run([LLVM/'ld.lld.exe','-r',obj,abso,'-o',combined],'link-ABS-masquerade');abssym=host.ELF(combined).symbol[name];assert abssym['type']==2 and abssym['index']==0xfff1
  try:inspect(combined,plan,source)
  except AssertionError:rejected.append('standalone_missing_callee_ABS_masquerade');negative_fixture_records.append(dict(case='standalone_missing_callee_ABS_masquerade',path=str(combined),sha256=SHA(combined.read_bytes())))
  else:raise AssertionError('ABS masquerade accepted')
  original=elf.symbol[plan['defined_symbols'][0]['name']];table=next(s for s in elf.sections if s['type']==2);ix=next(k for k,s in enumerate(elf.symbols)if s is original);captured_shndx_offset=table['offset']+ix*16+14;bad=bytearray(elf.raw);struct.pack_into('<H',bad,captured_shndx_offset,0xfff1);captured_fixture=folder/'captured-FUNC-SHN-ABS.negative-fixture';captured_fixture.write_bytes(bad);mutated=host.ELF(captured_fixture).symbol[original['name']];assert mutated==dict(original,index=0xfff1)
  try:inspect(captured_fixture,plan,source)
  except AssertionError:rejected.append('captured_FUNC_section_changed_to_ABS');negative_fixture_records.append(dict(case='captured_FUNC_section_changed_to_ABS',path=str(captured_fixture),sha256=SHA(captured_fixture.read_bytes())))
  else:raise AssertionError('Captured ABS FUNC accepted')
  typed_views=[]
  view_name='__tsl9v4160_address_191c6';original_view=elf.symbol[view_name];helper_symbol=elf.symbol['__tsl9v4160_captured_body_191c6'];assert original_view['type']==0 and original_view['size']==0 and original_view['index']==helper_symbol['index']and helper_symbol['type']==2
  view_index=next(k for k,z in enumerate(elf.symbols)if z is original_view);view_bad=bytearray(elf.raw);view_info_offset=table['offset']+view_index*16+12;view_bad[view_info_offset]=(view_bad[view_info_offset]&0xf0)|2
  view_fixture=folder/'opaque-address-191c6-FUNC.negative-fixture';view_fixture.write_bytes(view_bad);changed_view=host.ELF(view_fixture).symbol[view_name];assert changed_view==dict(original_view,type=2)and sum(x!=y for x,y in zip(elf.raw,view_bad))==1
  try:inspect(view_fixture,plan,source)
  except AssertionError:rejected.append('opaque_address_191c6_type_changed_to_FUNC');negative_fixture_records.append(dict(case='opaque_address_191c6_type_changed_to_FUNC',path=str(view_fixture),sha256=SHA(view_fixture.read_bytes())))
  else:raise AssertionError('Original opaque address type mutation accepted')
  typed_views.append(dict(path=str(view_fixture),sha256=SHA(view_fixture.read_bytes()),original=original_view,mutated=changed_view,helper=helper_symbol,only_st_type_changed=True))
  captured_raw=captured_fixture.read_bytes();changed_offsets=[at for at,(before,after)in enumerate(zip(elf.raw,captured_raw))if before!=after]
  assert len(captured_raw)==len(elf.raw)and set(changed_offsets)=={captured_shndx_offset,captured_shndx_offset+1}
  assert str(captured_fixture)not in{row['path']for row in typed_views}
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),allocated_bytes=plan['allocated_bytes'],sections=len(plan['sections']),FUNC=37,NOTYPE_views=1,relocations=len(plan['relocations']),undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_final_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),numeric_witness_is_firmware=False,countercases_rejected=rejected,negative_fixture_records=negative_fixture_records,missing_callee_ABS_symbol=abssym,missing_callee_ABS_countercase=dict(path=str(combined),sha256=SHA(combined.read_bytes()),symbol=abssym),captured_FUNC_ABS_countercase=dict(original=original,mutated=mutated,path=str(captured_fixture),sha256=SHA(captured_raw),only_st_shndx_changed=True,st_shndx_file_offset=captured_shndx_offset,changed_byte_offsets=changed_offsets),typed_view_countercases=typed_views,unproved_hole_zero_provider_rejected=True,commands=commands)
 # Audit serialized fixture references against actual files, not loop variables.
 for mode in modes.values():
  rows=mode['negative_fixture_records'];assert len(rows)==len({row['path']for row in rows})==6 and {r['case']for r in rows}==set(mode['countercases_rejected'])
  for row in rows:assert SHA(Path(row['path']).read_bytes())==row['sha256']
  missing=mode['missing_callee_ABS_countercase'];assert SHA(Path(missing['path']).read_bytes())==missing['sha256']and host.ELF(Path(missing['path'])).symbol[missing['symbol']['name']]==missing['symbol']
  case=mode['captured_FUNC_ABS_countercase'];actual_path=Path(case['path']);assert actual_path.name=='captured-FUNC-SHN-ABS.negative-fixture'and SHA(actual_path.read_bytes())==case['sha256']
  assert host.ELF(actual_path).symbol[case['original']['name']]==case['mutated']==dict(case['original'],index=0xfff1)
  before=Path(mode['object']).read_bytes();after=actual_path.read_bytes();offset=case['st_shndx_file_offset'];assert len(before)==len(after)and[at for at,(x,y)in enumerate(zip(before,after))if x!=y]==case['changed_byte_offsets']==[offset,offset+1]
  for view in mode['typed_view_countercases']:
   actual=Path(view['path']);assert SHA(actual.read_bytes())==view['sha256']and host.ELF(actual).symbol[view['original']['name']]==view['mutated']==dict(view['original'],type=2)
 assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
 result=dict(schema='ID2966-actual36-direct-closure-native-audit-v1',passed=True,source_firmware_sha256=SHA(source),plan_sha256=SHA((ROOT/'plan.json').read_bytes()),source_files={n:SHA((ROOT/n).read_bytes())for n in['src/direct_closure_native.c','src/direct_closure_native.h','cfg-proof.json','generate-closure.py','audit-closure.py','component.ld','address-witness.ld','prepare-proof.py','closure-followup-triage.json']},host_ELF_parser_sha256=SHA(PARSER.read_bytes()),tools={str(p):SHA(p.read_bytes())for p in[LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,all_holes_or_indirect_targets_closed=False,FUNC_size_is_entry_fragment_only=True,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,bytes=plan['allocated_bytes'],fragments=len(plan['sections']),FUNC=37,NOTYPE_views=1,relocations=len(plan['relocations']),strict_UND=len(plan['expected_undefined_symbols']),C_CPP_equal=True,receipt=str(work/'verification.json'))))

if __name__=='__main__':main()
