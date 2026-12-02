"""Actual C/C++ ELF checks and actual counterfixtures, host-only."""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,json,re,struct,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py';LLVM=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
spec=importlib.util.spec_from_file_location('ELF',PARSER);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def inspect(path,plan,source):
 elf=host.ELF(Path(path));assert elf.kind==1
 assert {s['name']for s in elf.sections if s['flags']&2 and s['size']}=={s['name']for s in plan['sections']}
 for section in plan['sections']:
  actual=elf.names[section['name']];assert actual['flags']==6 and actual['type']==1 and actual['addr']==0 and actual['size']==12
  assert actual['data']==source[section['originalVA']-0x8000:section['originalVA']-0x8000+12]and SHA(actual['data'])==section['sha256']
 assert {s['name']for s in elf.symbols if s['binding']==1 and 0<s['index']<len(elf.sections)}=={s['name']for s in plan['defined_symbols']}
 assert not [s for s in elf.symbols if s['binding']==1 and s['index']==0xfff1]
 for sym in plan['defined_symbols']:
  actual=elf.symbol[sym['name']];assert actual['type']==2 and actual['binding']==1 and actual['size']==12 and actual['value']==0 and 0<actual['index']<len(elf.sections)and elf.sections[actual['index']]['name']==sym['section']
 assert {s['name']for s in elf.symbols if s['name']and s['index']==0}=={'__tsl9v4160_ram'};ram=elf.symbol['__tsl9v4160_ram'];assert ram['type']==0 and ram['size']==0
 actual=Counter((r['section'],r['offset'],r['type'],host.normalized(elf,r,plan))for r in elf.relocs);expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])for r in plan['relocations']);assert actual==expected and sum(actual.values())==2
 high=next(r for r in elf.relocs if r['type']==23);low=next(r for r in elf.relocs if r['type']==25);assert high['offset']==2 and low['offset']==6 and high['section']==low['section'];assert host.normalized(elf,high,plan)==0x2000bf99 and host.normalized(elf,low,plan)==0xf668
 hi,lo=struct.unpack_from('<II',source,0xf668-0x8000);assert hi&127==0x17 and(lo&127)==0x23 and(lo>>12)&7==0 and(hi>>7)&31==(lo>>15)&31==14
 target=(0xf668+host.SX(hi&0xfffff000,32)+host.SX(((lo>>25)<<5)|((lo>>7)&31),12))&0xffffffff;assert target==0x2000bf99
 return elf
def main():
 plan=json.loads((ROOT/'plan.json').read_text());cfg=json.loads((ROOT/'cfg-proof.json').read_text());source=Path(cfg['source']['path']).read_bytes();assert SHA(source)==plan['source_firmware_sha256']==cfg['source']['sha256'];assert SHA((ROOT/'cfg-proof.json').read_bytes())==plan['CFG_review_sha256'];assert plan['code_bytes']==24 and plan['RO_bytes']==0 and len(plan['relocations'])==2
 for row in cfg['evidence_pins']:assert SHA(Path(row['path']).read_bytes())==row['sha256']
 meta=plan['expected_undefined_symbols']['__tsl9v4160_ram'];assert meta['role']=='existing_actual_RAM_carrier_address_reference'and meta['originalVA']==0x20004000 and meta['existing_actual_provider_contract'][0]['elf_type']==1 and meta['existing_actual_provider_contract'][0]['size']==35160
 baseline=host.ELF(Path(cfg['baseline_actual_object']));ram=baseline.symbol['__tsl9v4160_ram'];assert ram['type']==1 and ram['size']==35160 and ram['binding']==1 and ram['value']==0 and baseline.sections[ram['index']]['type']==8 and baseline.sections[ram['index']]['name']=='.bss.tsl9v4160.ram'
 covered=set()
 for row in plan['sections']:
  region=set(range(row['originalVA'],row['originalVA']+row['bytes']));assert not region&covered;covered|=region
  for old in cfg['existing_allocations'].values():assert not region&set(range(old['originalVA'],old['originalVA']+old['bytes']))
 assert covered=={v for n in cfg['instructions']for v in range(n['va'],n['va']+n['bytes'])}and len(covered)==24
 work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();commands=[];flags=[LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32']
  def run(args,label,ok=True):
   proc=subprocess.run([str(x)for x in args],cwd=folder,capture_output=True,timeout=60);log=proc.stdout+proc.stderr;(folder/(label+'.log')).write_bytes(log);commands.append(dict(argv=[str(x)for x in args],exit=proc.returncode,log_sha256=SHA(log)));assert(proc.returncode==0)==ok,(label,log.decode('utf-8','replace'));return log
  obj=folder/'residual-code-native.o';run(flags+['-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/residual_code_native.c','-o',obj],'compile');elf=inspect(obj,plan,source)
  strict=folder/'strict-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict-link',False);assert not strict.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))=={'__tsl9v4160_ram'}
  witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'numeric-witness');we=host.ELF(witness)
  for row in plan['sections']:assert we.names[row['name']]['addr']==row['originalVA']and we.names[row['name']]['data']==source[row['originalVA']-0x8000:row['originalVA']-0x8000+12]
  negatives=[]
  def record(tag,path,**meta):
   rejected=False
   try:inspect(path,plan,source)
   except(AssertionError,KeyError,StopIteration):rejected=True
   assert rejected,'actual fixture passed '+tag;negatives.append(dict(case=tag,path=str(path),sha256=SHA(path.read_bytes()),rejected_by_same_inspector=True,**meta))
  high=next(r for r in elf.relocs if r['type']==23);low=next(r for r in elf.relocs if r['type']==25)
  for tag,row in [('wrong_LOW_I',low),('HI_addend',high),('HI_target',high),('LOW_anchor_addend',low)]:
   bad=bytearray(elf.raw);at=row['record_file_offset']
   if tag=='wrong_LOW_I':info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,(info&~255)|24)
   elif tag=='HI_target':index=next(k for k,s in enumerate(elf.symbols)if s is elf.symbol['__tsl9v4160_call_9ae4']);struct.pack_into('<I',bad,at+4,(index<<8)|23)
   else:struct.pack_into('<i',bad,at+8,row['addend']+1)
   path=folder/(tag+'.negative-fixture');path.write_bytes(bad);record(tag,path)
  table=next(s for s in elf.sections if s['type']==2);original=elf.symbol['__tsl9v4160_call_9ae4'];index=next(k for k,s in enumerate(elf.symbols)if s is original);at=table['offset']+index*16+14;bad=bytearray(elf.raw);struct.pack_into('<H',bad,at,0xfff1);path=folder/'captured-FUNC-SHN-ABS.negative-fixture';path.write_bytes(bad);changed=host.ELF(path).symbol[original['name']];assert changed==dict(original,index=0xfff1);assert [i for i,(a,b)in enumerate(zip(elf.raw,bad))if a!=b]==[at,at+1];record('captured_actual_FUNC_section_changed_to_ABS',path,original=original,mutated=changed,only_st_shndx_changed=True)
  bad=bytearray(elf.raw);bad[elf.names[plan['sections'][0]['name']]['offset']]^=1;path=folder/'captured-code-byte.negative-fixture';path.write_bytes(bad);record('captured_code_byte_changed',path)
  asm=folder/'RAM-ABS.s';asm.write_text('.globl __tsl9v4160_ram\n.type __tsl9v4160_ram,@object\n.set __tsl9v4160_ram,0x20004000\n.size __tsl9v4160_ram,35160\n');fake=folder/'RAM-ABS.o';combined=folder/'RAM-ABS-combined.o';run(flags+['-x','assembler','-c',asm,'-o',fake],'compile-RAM-ABS');run([LLVM/'ld.lld.exe','-r',obj,fake,'-o',combined],'link-RAM-ABS');rs=host.ELF(combined).symbol['__tsl9v4160_ram'];assert rs['index']==0xfff1 and rs['type']==1 and rs['size']==35160;record('missing_RAM_numeric_ABS_OBJECT_masquerade',combined,symbol=rs)
  asm=folder/'extra-storage.s';asm.write_text('.section .text.unproved_gap_zero,"ax",@progbits\n.byte 0\n');fake=folder/'extra-storage.o';combined=folder/'extra-storage-combined.o';run(flags+['-x','assembler','-c',asm,'-o',fake],'compile-extra-storage');run([LLVM/'ld.lld.exe','-r',obj,fake,'-o',combined],'link-extra-storage');record('unproved_extra_storage',combined)
  assert len(negatives)==8 and len({x['path']for x in negatives})==8
  for row in negatives:
   assert SHA(Path(row['path']).read_bytes())==row['sha256']
   if 'mutated'in row:assert host.ELF(Path(row['path'])).symbol[row['original']['name']]==row['mutated']
   if 'symbol'in row:assert host.ELF(Path(row['path'])).symbol[row['symbol']['name']]==row['symbol']
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),code_bytes=24,RO_bytes=0,allocation_sections=2,defined_FUNC_count=2,relocations=2,undefined_symbols=['__tsl9v4160_ram'],strict_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),numeric_witness_is_firmware=False,negative_fixture_records=negatives,commands=commands)
 assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
 result=dict(schema='ID2966-residual2-native-actual-audit-v1',passed=True,source_firmware_sha256=SHA(source),source_files={name:SHA((ROOT/name).read_bytes())for name in ['src/residual_code_native.c','src/residual_code_native.h','plan.json','cfg-proof.json','generate-residual.py','audit-native.py','component.ld','address-witness.ld']},host_parser_sha256=SHA(PARSER.read_bytes()),tools={str(p):SHA(p.read_bytes())for p in [LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,all_final_original_bytes_equal=True,new_RAM_allocated=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
 (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(passed=True,code=24,FUNC=2,relocations=2,strict_UND=1,actual_negative_per_mode=8,C_CPP_equal=True,receipt=str(work/'verification.json'))))
if __name__=='__main__':main()
