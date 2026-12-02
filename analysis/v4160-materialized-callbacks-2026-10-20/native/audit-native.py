"""C/C++ actual ELF callback audit, with identity/provider counterfixtures."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,importlib.util,json,re,struct,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py';LLVM=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
spec=importlib.util.spec_from_file_location('ELF',PARSER);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def raw_symbol(elf,name):
 found=[]
 for table in elf.sections:
  if table['type']!=2:continue
  strings=elf.sections[table['link']]['data']
  for off in range(0,table['size'],16):
   start=struct.unpack_from('<I',table['data'],off)[0]
   if strings[start:strings.index(0,start)].decode()==name:found.append(table['offset']+off)
 assert len(found)==1;at=found[0];return dict(offset=at,other=elf.raw[at+13])

def inspect(path,plan,source):
 elf=host.ELF(Path(path));assert elf.kind==1
 assert {s['name']for s in elf.sections if s['flags']&2 and s['size']}=={s['name']for s in plan['sections']}
 assert sum(s['size']for s in elf.sections if s['flags']&2 and s['size'])==plan['allocated_bytes']
 for section in plan['sections']:
  actual=elf.names[section['name']];assert actual['type']==1 and actual['addr']==0 and actual['size']==section['bytes'] and actual['flags']==(6 if section['kind']=='code'else 2)
  sh=struct.unpack_from('<I',elf.raw,32)[0]+40*actual['index'];assert struct.unpack_from('<I',elf.raw,sh+32)[0]==(2 if section['kind']=='code'else section.get('alignment',1))
  original=source[section['originalVA']-0x8000:section['originalVA']-0x8000+section['bytes']]
  assert SHA(original)==section['sha256']
  if section['kind']=='code':assert actual['data']==original and actual['flags']&4
  else:
   assert section['kind']=='RO'and not actual['flags']&4;initial=bytearray(original)
   for expression in plan['relative32_expressions']:
    if expression['section']==section['name']:struct.pack_into('<I',initial,expression['offset'],expression['initial_u32'])
   assert actual['data']==initial and SHA(initial)==section['pre_relocation_sha256']
 for symbol in plan['defined_symbols']:
  actual=elf.symbol[symbol['name']];assert raw_symbol(elf,symbol['name'])['other']==0;assert actual['binding']==1 and actual['type']==symbol['elf_type']and actual['size']==symbol['size']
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

def main():
 plan=json.loads((ROOT/'plan.json').read_text());cfg=json.loads((ROOT/'cfg-proof.json').read_text());source=Path(cfg['source']['path']).read_bytes();assert SHA(source)==plan['source_firmware_sha256']==cfg['source']['sha256'];assert SHA((ROOT/'cfg-proof.json').read_bytes())==plan['CFG_review_sha256'];assert plan['code_bytes']==sum(x['bytes']for x in cfg['physical_fragments']) and plan['RO_bytes']==sum(x['bytes']for x in cfg['literal_readonly_views']) and len(plan['relocations'])==len(cfg['direct_controls'])+2*len(cfg['normal_PCREL_pairs']) and plan['PCREL_pair_count']==len(cfg['normal_PCREL_pairs']) and plan['total_direct_control_relocations']==len(cfg['direct_controls'])
 for row in cfg['evidence_pins']:assert SHA(Path(row['path']).read_bytes())==row['sha256']
 assert len([s for s in plan['defined_symbols']if s['elf_type']==2])==len(cfg['requested_entry_symbols']);assert {s['name']for s in plan['defined_symbols']if s['elf_type']==0}=={s['name']for s in cfg['requested_entry_symbols']if s['name'].startswith('__tsl9v4160_address_')}|{s['address_symbol']for s in cfg['literal_readonly_views']if s.get('address_symbol')}
 rammeta=plan['expected_undefined_symbols']['__tsl9v4160_ram'];assert rammeta['role']=='existing_actual_RAM_carrier_address_reference'and rammeta['originalVA']==0x20004000 and any(p['elf_type']==1 and p['size']==35160 for p in rammeta['existing_actual_provider_contract'])
 baseline=host.ELF(Path(cfg['baseline_actual_object']));ram=baseline.symbol['__tsl9v4160_ram'];assert ram['type']==1 and ram['size']==35160 and ram['binding']==1 and ram['value']==0 and baseline.sections[ram['index']]['type']==8
 covered=set()
 for section in plan['sections']:
  region=set(range(section['originalVA'],section['originalVA']+section['bytes']));assert not region&covered;covered|=region
  for old in cfg['existing_allocations'].values():assert not region&set(range(old['originalVA'],old['originalVA']+old['bytes']))
 assert covered=={v for n in cfg['instructions']for v in range(n['va'],n['va']+n['bytes'])}|{v for f in cfg['literal_readonly_views']for v in range(f['originalVA'],f['originalVA']+f['bytes'])} and len(covered)==plan['allocated_bytes']
 for row in plan['required_existing_code_storage']:
  assert SHA(Path(row['baseline_receipt']).read_bytes())==row['baseline_receipt_sha256']and SHA(baseline.raw)==row['baseline_actual_object_sha256'];s=baseline.names[row['section']];sym=baseline.symbol[row['real_provider']]
  assert s['data']==source[row['originalVA']-0x8000:row['originalVA']-0x8000+row['bytes']]and SHA(s['data'])==row['sha256']and s['flags']==6 and s['size']==row['bytes']
  assert sym['binding']==1 and sym['type']==row['provider_elf_type'] and sym['size']==row['provider_size'] and sym['value']==row['provider_section_value'] and baseline.sections[sym['index']]['name']==row['section']
  assert sum(r['section']==row['section']for r in baseline.relocs)==row['existing_RELA_count'];assert not any(row['originalVA']<=r['originalPC']<row['originalVA']+row['bytes']for r in plan['relocations'])
  for edge in row['new_to_old_control_edges']:
   actual=[r for r in plan['relocations']if r['originalPC']==edge['sourcePC']];assert len(actual)==1 and actual[0]['target']==row['real_provider']and actual[0]['final_original_target']==edge['targetPC']and not edge['is_fallthrough']
 for row in plan['required_existing_readonly_storage']:
  sec=baseline.names[row['section']];assert (sec['type'],sec['flags'],sec['size'],SHA(sec['data']))==(row['section_type'],row['flags'],row['bytes'],row['sha256'])
  assert sum(x['section']==row['section']for x in baseline.relocs)==row['existing_RELA_count']
  for symbol in row['symbols']:
   actual=baseline.symbol[symbol['name']];assert (actual['type'],actual['binding'],actual['size'],actual['value'],raw_symbol(baseline,symbol['name'])['other'])==(symbol['elf_type'],symbol['bind'],symbol['size'],symbol['section_value'],symbol['visibility']);assert baseline.sections[actual['index']]['name']==row['section']
 for d in plan['observed_readonly_domains']:
  assert d['read_offsets']==list(range(274))and d['bytes']==274 and d['read_width']==1 and not d['original_C_same_object_proved'];areas=[]
  for c in d['coverage']:
   if c['existing']:s=next(x for x in plan['required_existing_readonly_storage']if x['section']==c['section']);assert c['originalVA']==s['originalVA']and c['bytes']==s['bytes']
   else:s=next(x for x in plan['sections']if x['name']==c['section']);assert s['kind']=='RO'and c['originalVA']==s['originalVA']and c['bytes']==s['bytes']
   areas.extend(range(c['originalVA'],c['originalVA']+c['bytes']))
  assert len(areas)==len(set(areas))==274 and set(areas)==set(range(d['originalVA'],d['end_exclusive']))
 work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();commands=[];flags=[LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32']
  def run(args,label,ok=True):
   proc=subprocess.run([str(x)for x in args],cwd=folder,capture_output=True,timeout=60);log=proc.stdout+proc.stderr;(folder/(label+'.log')).write_bytes(log);commands.append(dict(argv=[str(x)for x in args],exit=proc.returncode,log_sha256=SHA(log)));assert(proc.returncode==0)==ok,(label,log.decode('utf-8','replace'));return log
  obj=folder/'materialized-callbacks-native.o';run(flags+['-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/materialized_callbacks_native.c','-o',obj],'compile');elf=inspect(obj,plan,source)
  strict=folder/'strict-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict-link',False);assert not strict.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(plan['expected_undefined_symbols'])
  witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'numeric-witness');we=host.ELF(witness)
  for row in plan['sections']:assert we.names[row['name']]['addr']==row['originalVA']and we.names[row['name']]['data']==source[row['originalVA']-0x8000:row['originalVA']-0x8000+row['bytes']]
  negatives=[]
  def record(tag,path,**meta):
   rejected=False
   try:inspect(path,plan,source)
   except(AssertionError,KeyError,StopIteration):rejected=True
   assert rejected,'actual fixture passed '+tag;negatives.append(dict(case=tag,path=str(path),sha256=SHA(path.read_bytes()),rejected_by_same_inspector=True,**meta))
  for tag,typ in [('drop_control_relocation',17),('control_addend',17),('LOW_I_anchor_addend',24),('wrong_LOW_S_to_I',25),('HI_addend',23)]:
   row=next(r for r in elf.relocs if r['type']==typ);bad=bytearray(elf.raw);at=row['record_file_offset']
   if tag in ['drop_control_relocation','wrong_LOW_S_to_I']:info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,(info&~255)|(24 if typ==25 else 0))
   else:struct.pack_into('<i',bad,at+8,row['addend']+1)
   path=folder/(tag+'.negative-fixture');path.write_bytes(bad);record(tag,path)
  table=next(s for s in elf.sections if s['type']==2);definition=next(s for s in plan['defined_symbols']if s['elf_type']==2);original=elf.symbol[definition['name']];index=next(k for k,s in enumerate(elf.symbols)if s is original);at=table['offset']+index*16+14;bad=bytearray(elf.raw);struct.pack_into('<H',bad,at,0xfff1);path=folder/'captured-FUNC-SHN-ABS.negative-fixture';path.write_bytes(bad);changed=host.ELF(path).symbol[original['name']];assert changed==dict(original,index=0xfff1)and [i for i,(a,b)in enumerate(zip(elf.raw,bad))if a!=b]==[at,at+1];record('captured_actual_FUNC_section_changed_to_ABS',path,original=original,mutated=changed,only_st_shndx_changed=True)
  for alias in [s for s in plan['defined_symbols']if s['elf_type']==0]:
   original=elf.symbol[alias['name']];index=next(k for k,s in enumerate(elf.symbols)if s is original);at=table['offset']+index*16+12;bad=bytearray(elf.raw);bad[at]=(bad[at]&0xf0)|2;path=folder/(alias['name']+'-FUNC.negative-fixture');path.write_bytes(bad);changed=host.ELF(path).symbol[original['name']];assert changed==dict(original,type=2)and sum(a!=b for a,b in zip(elf.raw,bad))==1;record('original_address_view_type_changed_to_FUNC_'+alias['name'],path,original=original,mutated=changed,only_st_type_changed=True)
  chosen=next(s for s in plan['defined_symbols']if s['elf_type']==0);bad=bytearray(elf.raw);bad[raw_symbol(elf,chosen['name'])['offset']+13]=2;path=folder/'canonical-view-hidden-visibility.negative-fixture';path.write_bytes(bad);record('canonical_view_wrong_visibility',path)
  ro=next(s for s in plan['sections']if s['kind']=='RO');bad=bytearray(elf.raw);bad[elf.names[ro['name']]['offset']]^=1;path=folder/'observed-RO-byte.negative-fixture';path.write_bytes(bad);record('observed_RO_byte_changed',path)
  bad=bytearray(elf.raw);bad[elf.names[plan['sections'][0]['name']]['offset']]^=1;path=folder/'captured-code-byte.negative-fixture';path.write_bytes(bad);record('captured_code_byte_changed',path)
  for tag,name,typ,size in [('missing-callee','__tsl9v4160_call_82a8','function',0),('missing-RAM','__tsl9v4160_ram','object',35160)]:
   asm=folder/(tag+'-ABS.s');asm.write_text('.globl '+name+'\n.type '+name+',@'+typ+'\n.set '+name+','+hex(plan['expected_undefined_symbols'][name]['originalVA'])+'\n.size '+name+','+str(size)+'\n');fake=folder/(tag+'-ABS.o');combined=folder/(tag+'-ABS-combined.o');run(flags+['-x','assembler','-c',asm,'-o',fake],'compile-'+tag+'-ABS');run([LLVM/'ld.lld.exe','-r',obj,fake,'-o',combined],'link-'+tag+'-ABS');actual=host.ELF(combined).symbol[name];assert actual['index']==0xfff1 and actual['type']==(2 if typ=='function'else 1)and actual['size']==size;record(tag+'_numeric_ABS_masquerade',combined,symbol=actual)
  asm=folder/'extra-storage.s';asm.write_text('.section .text.unproved_gap_zero,"ax",@progbits\n.byte 0\n');fake=folder/'extra-storage.o';combined=folder/'extra-storage-combined.o';run(flags+['-x','assembler','-c',asm,'-o',fake],'compile-extra-storage');run([LLVM/'ld.lld.exe','-r',obj,fake,'-o',combined],'link-extra-storage');record('unproved_extra_storage',combined)
  asm=folder/'forbidden-whole274.s';asm.write_text('.section .rodata.tsl9v4160.readonly_view_1a4f4,"a",@progbits\n.space 238\n');fake=folder/'forbidden-whole274.o';combined=folder/'forbidden-whole274-combined.o';run(flags+['-x','assembler','-c',asm,'-o',fake],'compile-forbidden-whole274');run([LLVM/'ld.lld.exe','-r',obj,fake,'-o',combined],'link-forbidden-whole274');actual=host.ELF(combined);assert actual.names['.rodata.tsl9v4160.readonly_view_1a4f4']['size']==274;record('forbidden_whole274_reallocates_existing45B',combined)
  assert len(negatives)==len({x['path']for x in negatives})
  for row in negatives:
   assert SHA(Path(row['path']).read_bytes())==row['sha256']
   if 'mutated'in row:assert host.ELF(Path(row['path'])).symbol[row['original']['name']]==row['mutated']
   if 'symbol'in row:assert host.ELF(Path(row['path'])).symbol[row['symbol']['name']]==row['symbol']
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),code_bytes=plan['code_bytes'],RO_bytes=plan['RO_bytes'],allocation_sections=len(plan['sections']),defined_FUNC_count=sum(s['elf_type']==2 for s in plan['defined_symbols']),defined_NOTYPE_count=sum(s['elf_type']==0 for s in plan['defined_symbols']),relocations=len(plan['relocations']),undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),numeric_witness_is_firmware=False,negative_fixture_records=negatives,commands=commands)
 assert modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['numeric_witness_sha256']==modes['cpp']['numeric_witness_sha256']
 result=dict(schema='ID2966-materialized-callable-native-actual-audit-v1',passed=True,source_firmware_sha256=SHA(source),source_files={name:SHA((ROOT/name).read_bytes())for name in ['src/materialized_callbacks_native.c','src/materialized_callbacks_native.h','plan.json','cfg-proof.json','prepare-proof.py','generate-native.py','audit-native.py','component.ld','address-witness.ld']},host_parser_sha256=SHA(PARSER.read_bytes()),tools={str(p):SHA(p.read_bytes())for p in [LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,all_final_original_bytes_equal=True,new_RAM_allocated=False,arbitrary_callback_domain_or_C_ABI_proved=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(passed=True,code=plan['code_bytes'],RO=plan['RO_bytes'],FUNC=sum(s['elf_type']==2 for s in plan['defined_symbols']),NOTYPE=sum(s['elf_type']==0 for s in plan['defined_symbols']),relocations=len(plan['relocations']),strict_UND=len(plan['expected_undefined_symbols']),actual_negative_per_mode=len(modes['c']['negative_fixture_records']),C_CPP_equal=True,receipt=str(work/'verification.json'))))
if __name__=='__main__':main()
