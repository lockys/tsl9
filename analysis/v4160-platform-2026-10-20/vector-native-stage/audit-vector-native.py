"""Compile and audit immutable ID2966 native vector bytes; never run target."""
from pathlib import Path
import collections,hashlib,json,re,struct,subprocess,uuid
ROOT=Path(__file__).resolve().parent
LLVM=Path(r'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
SOURCE=ROOT.parents[1]/'tsl9-version-download-2026-10-20/all-returned-options/ID-2966-V4.1.60/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x


class ELF:
 def __init__(self,path):
  self.raw=path.read_bytes();b=self.raw;assert b[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<H',b,18)[0]==243
  self.kind=struct.unpack_from('<H',b,16)[0];start=struct.unpack_from('<I',b,32)[0];stride,count,st=struct.unpack_from('<HHH',b,46);assert stride==40
  h=[struct.unpack_from('<10I',b,start+i*40) for i in range(count)];names=b[h[st][4]:h[st][4]+h[st][5]]
  string=lambda data,at:data[at:data.index(0,at)].decode('ascii')
  self.sections=[]
  for i,v in enumerate(h):self.sections.append(dict(index=i,name=string(names,v[0]),type=v[1],flags=v[2],addr=v[3],offset=v[4],size=v[5],link=v[6],info=v[7],entsize=v[9],data=b'' if v[1]==8 else b[v[4]:v[4]+v[5]]))
  self.names={s['name']:s for s in self.sections};self.symbols=[];tables={}
  for s in self.sections:
   if s['type']!=2:continue
   strings=self.sections[s['link']]['data'];table=[]
   for at in range(0,s['size'],16):
    name,value,size,info,other,index=struct.unpack_from('<IIIBBH',s['data'],at)
    table.append(dict(name=string(strings,name),value=value,size=size,type=info&15,binding=info>>4,index=index))
   tables[s['index']]=table;self.symbols.extend(table)
  self.symbol={s['name']:s for s in self.symbols if s['name']};self.relocs=[]
  for s in self.sections:
   if s['type']!=4:continue
   for at in range(0,s['size'],12):
    off,info,add=struct.unpack_from('<IIi',s['data'],at)
    self.relocs.append(dict(section=self.sections[s['info']]['name'],offset=off,type=info&255,symbol=tables[s['link']][info>>8],addend=add,record_file_offset=s['offset']+at))


def normalized(elf,rel,plan):
 sym=rel['symbol'];idx=sym['index']
 if idx==0:base=plan['expected_undefined_symbols'][sym['name']]['originalVA'] if sym['name'] else 0
 elif idx==0xfff1:base=sym['value']
 else:
  sec=elf.sections[idx]['name'];base=next(s['originalVA'] for s in plan['sections'] if s['name']==sec)+sym['value']
 return (base+rel['addend'])&0xffffffff


def inspect(path,plan,original):
 elf=ELF(path);assert elf.kind==1
 sections=plan['sections'];expected={s['name'] for s in sections}
 assert {s['name'] for s in elf.sections if s['flags']&2 and s['size']}==expected
 for s in sections:
  actual=elf.names[s['name']];assert actual['type']==1 and actual['size']==s['bytes'] and actual['addr']==0
  assert actual['data']==original[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
 und={s['name'] for s in elf.symbols if s['name'] and s['index']==0};assert und==set(plan['expected_undefined_symbols'])
 rels={(r['section'],r['offset']):r for r in elf.relocs};assert len(rels)==len(elf.relocs)==len(plan['relocations'])
 for r in plan['relocations']:
  actual=rels[(r['section'],r['offset'])]
  assert actual['type']==r['type_number'] and normalized(elf,actual,plan)==(r['target_originalVA']+r['addend'])&0xffffffff
 for s in plan['defined_symbols']:
  actual=elf.symbol[s['name']];assert actual['binding']==1 and actual['type']==s['elf_type'] and actual['size']==s['size']
  if s['section']=='ABS':assert actual['index']==0xfff1 and actual['value']==s['originalVA']
  else:assert elf.sections[actual['index']]['name']==s['section'] and actual['value']==s['originalVA']-next(x['originalVA'] for x in sections if x['name']==s['section'])
 # Independent source-role checks, not merely a comparison to generator plan.
 table=next(s for s in sections if s['kind']=='captured_view')
 for offset in range(0,328,4):
  word=struct.unpack_from('<I',original,table['originalVA']-0x8000+offset)[0];key=(table['name'],offset)
  if word:assert key in rels and rels[key]['type']==1 and normalized(elf,rels[key],plan)==word
  else:assert key not in rels
 pair_count=0
 for s in sections:
  if s['kind']=='captured_view':continue
  raw=elf.names[s['name']]['data'];off=0
  while off<len(raw):
   h=struct.unpack_from('<H',raw,off)[0];size=4 if h&3==3 else 2;key=(s['name'],off);pc=s['originalVA']+off
   if size==4:
    w=struct.unpack_from('<I',raw,off)[0];op=w&127
    if op==0x17:
     low=struct.unpack_from('<I',raw,off+4)[0];lowop=low&127;assert ((low>>15)&31)==((w>>7)&31)
     imm=(((low>>25)<<5)|((low>>7)&31)) if lowop==0x23 else low>>20
     target=(pc+SX(w&0xfffff000,32)+SX(imm,12))&0xffffffff
     assert rels[key]['type']==23 and normalized(elf,rels[key],plan)==target
     lr=rels[(s['name'],off+4)];assert lr['type']==(25 if lowop==0x23 else 24) and normalized(elf,lr,plan)==pc;pair_count+=1
    elif op==0x6f:assert rels[key]['type']==17
    elif op==0x63:assert rels[key]['type']==16
   else:
    q=h&3;f3=h>>13
    if q==1 and f3 in [1,5]:assert rels[key]['type']==45
    elif q==1 and f3 in [6,7]:assert rels[key]['type']==44
   off+=size
  assert off==len(raw)
 assert pair_count==18 and 51 not in {r['type'] for r in elf.relocs}
 base=elf.symbol['__tsl9v4160_vector_base'];view=elf.symbol['tsl9v4160_vector_captured_view']
 assert base['type']==0 and base['size']==0 and base['value']==0 and base['index']==view['index'] and view['size']==328
 assert sum(s['size'] for s in elf.sections if s['flags']&2 and s['size'])==1278
 return elf


def main():
 source=ROOT/'vector_native.c';assert source.is_file(),'Native implementation is not present yet'
 plan=json.loads((ROOT/'plan.json').read_text());original=SOURCE.read_bytes();assert SHA(original)==plan['source_firmware_sha256']
 work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();obj=folder/'vector-native.o';commands=[]
  def run(argv,label,expected=0):
   p=subprocess.run([str(a) for a in argv],capture_output=True,cwd=folder,timeout=60)
   (folder/(label+'.log')).write_bytes(p.stdout+p.stderr);commands.append(dict(argv=[str(a) for a in argv],exit=p.returncode,log_sha256=SHA(p.stdout+p.stderr)))
   assert (p.returncode==0)==(expected==0),(label,p.stderr.decode('utf-8','replace'))
   return p.stdout+p.stderr
  run([LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',source,'-o',obj],'compile')
  elf=inspect(obj,plan,original)
  strict=folder/'strict-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict-final-link',1)
  assert not strict.exists() and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(plan['expected_undefined_symbols'])
  witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'address-witness-only')
  we=ELF(witness);assert we.kind==2
  assert {s['name'] for s in we.sections if s['flags']&2 and s['size']}=={s['name'] for s in plan['sections']}
  for s in plan['sections']:
   actual=we.names[s['name']];assert actual['addr']==s['originalVA'] and actual['data']==original[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
  # Countercases prove byte and role checks reject materially wrong artifacts.
  counters=[]
  for kind in ['corrupt_RAM4_call','drop_vector_R32','wrong_LO12_S_type']:
   bad=bytearray(elf.raw)
   if kind=='corrupt_RAM4_call':
    s=next(s for s in plan['sections'] if s['originalVA']==0x1873e);bad[elf.names[s['name']]['offset']+6]^=0x10
   else:
    r=next(r for r in elf.relocs if r['type']==(1 if kind=='drop_vector_R32' else 25));at=r['record_file_offset']+4;info=struct.unpack_from('<I',bad,at)[0]
    struct.pack_into('<I',bad,at,(info&~255)|(0 if kind=='drop_vector_R32' else 24))
   p=folder/(kind+'.o');p.write_bytes(bad)
   try:inspect(p,plan,original)
   except AssertionError:counters.append(kind)
   else:raise AssertionError('Countercase was accepted: '+kind)
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),allocated_bytes=1278,relocations=len(elf.relocs),undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_final_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),numeric_witness_is_firmware=False,countercases_rejected=counters,commands=commands)
 assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
 report=dict(schema='ID2966-native-vector-component-audit-v1',passed=True,plan_sha256=SHA((ROOT/'plan.json').read_bytes()),source_firmware_sha256=SHA(original),source_files={n:SHA((ROOT/n).read_bytes()) for n in ['vector_native.c','vector_native.h','component.ld','address-witness.ld','audit-vector-native.py']},tools={str(p):SHA(p.read_bytes()) for p in [LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,native_BIN=False,IRQ_extent_proved=False,IRQ_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
 (work/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');(ROOT/'latest-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,allocated_bytes=1278,sections=len(plan['sections']),relocations=modes['c']['relocations'],strict_UND=len(plan['expected_undefined_symbols']),C_CPP_identical=True,receipt=str(work/'verification.json'),native_BIN=False)))


if __name__=='__main__':main()
