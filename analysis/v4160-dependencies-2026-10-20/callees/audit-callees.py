"""Native C/C++ static ELF/relocation audit. Never executes RV32."""
from pathlib import Path
import hashlib,importlib.util,json,re,struct,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
P=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
TOOLS=Path(r'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('host_elf_parser',PARSER);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)


def inspect(path,plan,source):
 elf=host.ELF(path);assert elf.kind==1
 assert {s['name'] for s in elf.sections if s['flags']&2 and s['size']}=={s['name'] for s in plan['sections']}
 assert sum(s['bytes'] for s in plan['sections'])==366
 for s in plan['sections']:
  actual=elf.names[s['name']];assert actual['type']==1 and actual['size']==s['bytes'] and actual['addr']==0
  assert actual['data']==source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']] and SHA(actual['data'])==s['sha256']
 for s in plan['defined_symbols']:
  actual=elf.symbol[s['name']];assert actual['binding']==1 and actual['type']==s['elf_type']==2 and actual['size']==s['size']
  assert elf.sections[actual['index']]['name']==s['section'] and actual['value']==0
 assert {s['name'] for s in elf.symbols if s['name'] and s['index']==0}==set(plan['expected_undefined_symbols'])=={'__tsl9v4160_data_2000c038'}
 rels={(r['section'],r['offset']):r for r in elf.relocs};assert len(rels)==len(elf.relocs)==len(plan['relocations'])
 for expected in plan['relocations']:
  actual=rels[(expected['section'],expected['offset'])]
  assert actual['type']==expected['type_number'] and host.normalized(elf,actual,plan)==expected['target_originalVA']+expected['addend']
 # Independent source-role requirements: every direct transfer and PCREL pair
 # must really have a corresponding relocation, including19296's tail-JAL.
 pair_count=0
 for s in plan['sections']:
  raw=elf.names[s['name']]['data'];off=0
  while off<len(raw):
   h=struct.unpack_from('<H',raw,off)[0];width=4 if h&3==3 else 2;key=(s['name'],off);pc=s['originalVA']+off
   if width==4:
    value=struct.unpack_from('<I',raw,off)[0];op=value&127
    if op==0x17:
     lo=struct.unpack_from('<I',raw,off+4)[0];assert lo&127==0x13 and ((lo>>15)&31)==((value>>7)&31)
     target=(pc+host.SX(value&0xfffff000,32)+host.SX(lo>>20,12))&0xffffffff
     assert target==0x2000c038 and rels[key]['type']==23 and host.normalized(elf,rels[key],plan)==target
     low=rels[(s['name'],off+4)];assert low['type']==24 and host.normalized(elf,low,plan)==pc;pair_count+=1
    elif op==0x6f:assert rels[key]['type']==17
    elif op==0x63:assert rels[key]['type']==16
   else:
    q=h&3;f3=h>>13
    if q==1 and f3 in [1,5]:assert rels[key]['type']==45
    elif q==1 and f3 in [6,7]:assert rels[key]['type']==44
   off+=width
  assert off==len(raw)
 assert pair_count==1 and 51 not in {r['type'] for r in elf.relocs}
 assert all(s['type']!=8 for s in elf.sections if s['flags']&2 and s['size'])
 return elf


def main():
 assert (ROOT/'src/callee_native.c').is_file(),'Native callee implementation is not present yet'
 plan=json.loads((ROOT/'plan.json').read_text());source=P.read_bytes();assert SHA(source)==plan['source_firmware_sha256']
 work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();obj=folder/'callee-native.o';commands=[]
  def run(argv,label,ok=True):
   p=subprocess.run([str(x) for x in argv],cwd=folder,capture_output=True,timeout=60);data=p.stdout+p.stderr
   (folder/(label+'.log')).write_bytes(data);commands.append(dict(argv=[str(x) for x in argv],exit=p.returncode,log_sha256=SHA(data)))
   assert (p.returncode==0)==ok,(label,data.decode('utf-8','replace'));return data
  run([TOOLS/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/callee_native.c','-o',obj],'compile')
  elf=inspect(obj,plan,source)
  strict=folder/'strict-incomplete.elf';log=run([TOOLS/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict-final-link',False)
  assert not strict.exists() and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(plan['expected_undefined_symbols'])
  witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([TOOLS/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'address-witness-only')
  we=host.ELF(witness);assert we.kind==2
  assert {s['name'] for s in we.sections if s['flags']&2 and s['size']}=={s['name'] for s in plan['sections']}
  for s in plan['sections']:assert we.names[s['name']]['addr']==s['originalVA'] and we.names[s['name']]['data']==source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
  rejected=[]
  for tag in ['ROM_indirect_call_byte','tail_jump_relocation','PCREL_low_role']:
   raw=bytearray(elf.raw)
   if tag=='ROM_indirect_call_byte':
    sec=next(s for s in plan['sections'] if s['originalVA']==0x81b0);raw[elf.names[sec['name']]['offset']+10]^=0x10
   else:
    r=next(r for r in elf.relocs if r['type']==(17 if tag=='tail_jump_relocation' else 24));at=r['record_file_offset']+4;info=struct.unpack_from('<I',raw,at)[0]
    struct.pack_into('<I',raw,at,(info&~255)|(0 if tag=='tail_jump_relocation' else 25))
   path=folder/(tag+'.negative-fixture');path.write_bytes(raw)
   try:inspect(path,plan,source)
   except AssertionError:rejected.append(tag)
   else:raise AssertionError('Countercase accepted')
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),allocated_bytes=366,relocations=len(elf.relocs),undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_final_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),numeric_witness_is_firmware=False,countercases_rejected=rejected,commands=commands)
 assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
 result=dict(schema='ID2966-native-seven-callees-audit-v1',passed=True,source_firmware_sha256=SHA(source),plan_sha256=SHA((ROOT/'plan.json').read_bytes()),host_ELF_parser_sha256=SHA(PARSER.read_bytes()),source_files={name:SHA((ROOT/name).read_bytes()) for name in ['src/callee_native.c','src/callee_native.h','component.ld','address-witness.ld','audit-callees.py','generate-callees.py','cfg-review.json']},tools={str(p):SHA(p.read_bytes()) for p in [TOOLS/'clang.exe',TOOLS/'ld.lld.exe']},modes=modes,native_BIN=False,unknown_runtime_pointers_preserved=True,source_types_or_IRQ_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
 (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,allocated_bytes=366,sections=8,relocations=modes['c']['relocations'],strict_UND=1,C_CPP_identical=True,receipt=str(work/'verification.json'),native_BIN=False)))


if __name__=='__main__':main()
