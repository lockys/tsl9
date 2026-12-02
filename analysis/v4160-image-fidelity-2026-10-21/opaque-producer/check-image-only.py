"""Source-image-only data producer. RV32 compilation/ELF parsing, never execution."""
from pathlib import Path
import argparse, hashlib, json, runpy, struct, subprocess, sys, uuid
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT=W/'experiments/tsl9-v4160-startup/build/retained-data-extension-3d426088c0054523ac9c7de854e10e8a/verification.json'
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
CLANG=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=p.relative_to(W).as_posix()if p.is_relative_to(W)else str(p),bytes=len(b),sha256=sha(b))
def rd(p):return json.loads(p.read_bytes())
def enc(v):return(json.dumps(v,indent=2)+'\n').encode()
def need(v,m):
 if not v:raise AssertionError(m)
need(sha(READER.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pinned ELF parser')
ELF=runpy.run_path(str(READER))['ELF32']
def derive():
 raw=FW.read_bytes();need(len(raw)==76800 and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Fixed original source')
 need(sha(RECEIPT.read_bytes())=='cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805','Pinned current681 receipt')
 base=rd(RECEIPT);need(base['passed']and len(base['allocations'])==681,'Actual current681 allocation map')
 modes={};covered=None
 for mode,row in base['modes'].items():
  op=Path(row['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf';e=ELF(op);w=ELF(wp)
  need(sha(e.raw)==row['integrated_sha256']=='1bd73c6ac3577dadc86b0cd4ea3e52764108010450abc8f96270dd9045e91d79','Actual baseline object bytes')
  need(sha(w.raw)==row['numeric_witness_sha256']=='7a54eba3ed510d780dcf3c490e6c0c4d1019deb56e70744c026247894afad9cc','Actual baseline numeric witness')
  need(e.und()=={'__tsl9v4160_rom_entry'}and len(e.relocations)==8280,'Actual resident obligation and all inherited RELA')
  need({s['name']for s in e.sections if s['flags']&2 and s['size']}==set(base['allocations']),'Actual681 allocated sections')
  cov=set();observed=[]
  for name,a in base['allocations'].items():
   sec=e.bysection[name];ws=w.bysection[name];need(sec['size']==a['bytes'] and sec['flags']==a['flags'],'Actual inherited section size/flags')
   if a['kind']=='RAM':need(sec['type']==ws['type']==8,'RAM remains NOBITS');continue
   start=a['originalVA'];end=start+a['bytes'];need(0x8000<=start<end<=0x1ac00,'Inherited source range')
   need(ws['address']==start and ws['data']==raw[start-0x8000:end-0x8000],'Every inherited source byte equals actual witness')
   points=set(range(start,end));need(not cov&points,'No inherited physical storage overlap');cov|=points
   observed.append(dict(section=name,originalVA=start,bytes=end-start,witness_sha256=sha(ws['data'])))
  need(len(cov)==76705,'Independently checked source coverage76705')
  if covered is not None:need(cov==covered,'C/C++ physical coverage equality')
  covered=cov;modes[mode]=dict(object=pin(op),numeric_witness=pin(wp),allocations=681,RELA=8280,UND=['__tsl9v4160_rom_entry'],source_bytes_checked=len(cov),source_sections_checked=len(observed),source_section_digest=sha(enc(observed)))
 missing=sorted(set(range(0x8000,0x1ac00))-covered);spans=[]
 for p in missing:
  if spans and spans[-1][1]==p:spans[-1][1]=p+1
  else:spans.append([p,p+1])
 need(len(missing)==95 and len(spans)==10,'Exactly10 remaining source spans95B')
 sections=[]
 for a,z in spans:
  blob=raw[a-0x8000:z-0x8000];sections.append(dict(name='.rodata.tsl9v4160.image_only_'+format(a,'x'),symbol='__tsl9v4160_image_only_'+format(a,'x'),originalVA=a,end_exclusive=z,bytes=z-a,kind='opaque-image',flags=2,alignment=1,sha256=sha(blob),raw_hex=blob.hex(),capture_role='source-image-fidelity-only; no original data/code/padding or execution-role assertion'))
 header='#ifndef TSL9_V4160_IMAGE_ONLY_NATIVE_H\n#define TSL9_V4160_IMAGE_ONLY_NATIVE_H\n#include <stdint.h>\n/* Opaque source-byte views only. No original C type or ABI is asserted. */\n#ifdef __cplusplus\nextern "C" {\n#endif\n'
 source='#include "image_only_native.h"\n/* Opaque image fidelity, including unknown-role/decodable/zero bytes.\n * No canonical provider or semantic code/data classification is supplied. */\n'
 for s in sections:
  header+='extern const uint8_t '+s['symbol']+'['+str(s['bytes'])+'];\n'
  source+='\n/* Original '+format(s['originalVA'],'X')+'..'+format(s['end_exclusive'],'X')+'; opaque-image. */\n__attribute__((used, aligned(1), section("'+s['name']+'")))\nconst uint8_t '+s['symbol']+'['+str(s['bytes'])+'] = {\n'
  values=bytes.fromhex(s['raw_hex'])
  for i in range(0,len(values),16):source+='    '+','.join('0x%02x'%v for v in values[i:i+16])+',\n'
  source+='};\n'
 header+='#ifdef __cplusplus\n}\n#endif\n#endif\n'
 src=source.encode();hdr=header.encode()
 plan=dict(schema='ID2966-source-image-only-native-plan-v1',source='src/image_only_native.c',header='src/image_only_native.h',source_sha256=sha(src),header_sha256=sha(hdr),source_firmware_sha256=sha(raw),baseline_receipt=pin(RECEIPT),baseline_actual_modes=modes,sections=sections,defined_symbols=[dict(name=s['symbol'],section=s['name'],originalVA=s['originalVA'],elf_type=1,size=s['bytes'])for s in sections],relocations=[],expected_undefined_symbols={},new_code_bytes=0,new_opaque_image_bytes=95,semantic_providers_added=0,canonical_symbols_added=0,original_type_or_extent_proved=False,original_runtime_contracts_closed=0,physical_layout_or_memory_proved=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False,checker_sha256=sha(Path(__file__).read_bytes()))
 return plan,src,hdr
def inspect(path,plan):
 e=ELF(path);need(e.kind==1,'Actual RV32 ET_REL')
 rows=plan['sections'];allocated=[s for s in e.sections if s['flags']&2 and s['size']]
 need(len(allocated)==10 and{s['name']for s in allocated}=={r['name']for r in rows},'Exactly10 opaque source-image allocations')
 need(not e.und()and not e.relocations,'Zero actual UND/RELA')
 defs=[s for s in e.symbols if s['name']and s['binding']in(1,2)and s['index']]
 need(len(defs)==10 and {s['name']for s in defs}=={r['symbol']for r in rows},'Exact10 private globals without canonical/ABS aliases')
 for r in rows:
  s=e.bysection[r['name']];v=e.symbol(r['symbol'])
  need((s['type'],s['flags'],s['size'],s['align'])==(1,2,r['bytes'],1),'PROGBITS readonly opaque image size/alignment')
  need(s['data']==bytes.fromhex(r['raw_hex']) and sha(s['data'])==r['sha256'],'All opaque image bytes source-exact')
  need((v['index'],v['value'],v['size'],v['type'],v['binding'],v['other'])==(s['index'],0,r['bytes'],1,1,0),'True private OBJECT actualsize/offset')
 need(sum(s['size']for s in allocated)==95 and not any(s['flags']&4 for s in allocated),'Exactly95 bytes and no executable section')
 return dict(object=pin(path),kind=1,machine=243,allocations=10,opaque_image_bytes=95,code_bytes=0,UND=0,RELA=0,globals=[dict(name=s['name'],elf_type=s['type'],size=s['size'],section=e.sections[s['index']]['name'],offset=s['value'])for s in defs])
def negatives(path,plan,folder):
 e=ELF(path);first=plan['sections'][0];s=e.bysection[first['name']];v=e.symbol(first['symbol']);out=[]
 for case in('ABS_OBJECT','FUNC_type','NOTYPE','wrong_size','wrong_offset','weak','hidden','writable','executable_flags','alignment2','source_byte','extra_global','UND','added_R32'):
  b=bytearray(e.raw);at=v['record_offset'];sh=struct.unpack_from('<I',b,32)[0]
  if case=='ABS_OBJECT':struct.pack_into('<I',b,at+4,first['originalVA']);struct.pack_into('<H',b,at+14,0xfff1)
  elif case=='FUNC_type':b[at+12]=0x12
  elif case=='NOTYPE':b[at+12]=0x10
  elif case=='wrong_size':struct.pack_into('<I',b,at+8,first['bytes']+1)
  elif case=='wrong_offset':struct.pack_into('<I',b,at+4,1)
  elif case=='weak':b[at+12]=0x21
  elif case=='hidden':b[at+13]=2
  elif case in('writable','executable_flags'):struct.pack_into('<I',b,sh+s['index']*40+8,3 if case=='writable'else 6)
  elif case=='alignment2':struct.pack_into('<I',b,sh+s['index']*40+32,2)
  elif case=='source_byte':b[s['offset']]^=1
  elif case=='extra_global':
   q=next(x for x in e.symbols if x['name']and x['binding']==0 and x['index']);b[q['record_offset']+12]=0x10|q['type']
  elif case=='UND':struct.pack_into('<H',b,at+14,0)
  else:
   spare=e.bysection['.comment'];st=next(x for x in e.sections if x['type']==2);need(spare['size']>=12,'Room for real extra RELA')
   struct.pack_into('<I',b,sh+spare['index']*40+4,4);struct.pack_into('<I',b,sh+spare['index']*40+20,12)
   struct.pack_into('<II',b,sh+spare['index']*40+24,st['index'],s['index']);struct.pack_into('<I',b,sh+spare['index']*40+36,12);struct.pack_into('<IIi',b,spare['offset'],0,1,0)
  q=folder/('COUNTERCASE-'+case+'.o');q.write_bytes(b)
  try:inspect(q,plan)
  except(AssertionError,ValueError)as err:reason=str(err)
  else:raise AssertionError('Actual ELF mutant accepted: '+case)
  out.append(dict(case=case,**pin(q),rejected_by_same_inspector=True,reason=reason))
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--compile',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();need(sum((a.write,a.compile,a.check))==1,'One action')
 plan,src,hdr=derive();files={'src/image_only_native.c':src,'src/image_only_native.h':hdr,'plan.json':enc(plan)}
 if a.write:
  need(not(HERE/'final-audit.json').exists(),'Sealed scope')
  for n,b in files.items():q=HERE/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
 else:
  for n,b in files.items():need((HERE/n).read_bytes()==b,'Byte-exact generated source/plan '+n)
 if a.compile:
  need(not(HERE/'final-audit.json').exists(),'Sealed scope')
  folder=HERE/'build'/uuid.uuid4().hex;folder.mkdir(parents=True);modes={}
  pins={n:pin(HERE/n)for n in('src/image_only_native.c','src/image_only_native.h','plan.json','check-image-only.py')}
  flags=['--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror']
  for mode,lang,std in(('c','c','c11'),('cpp','c++','c++17')):
   d=folder/mode;d.mkdir();op=d/'image-only.o';cmd=[str(CLANG)]+flags+['-x',lang,'-std='+std,'-c',str(HERE/'src/image_only_native.c'),'-o',str(op)]
   r=subprocess.run(cmd,capture_output=True,timeout=60);(d/'compile.log').write_bytes(r.stdout+r.stderr);need(r.returncode==0,'Opaque-only source compile '+mode)
   modes[mode]=dict(command=cmd,actual_ELF=inspect(op,plan),negative_cases=negatives(op,plan,d))
  need(modes['c']['actual_ELF']['object']['sha256']==modes['cpp']['actual_ELF']['object']['sha256'],'C/C++ byte-identical actual objects')
  report=dict(schema='ID2966-image-only-standalone-compile-audit-v1',passed=True,source_files=pins,compiler=pin(CLANG),ELF_reader=pin(READER),modes=modes,baseline_link_performed=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False)
  q=folder/'verification.json';q.write_bytes(enc(report));(HERE/'latest-verification.json').write_bytes(enc(pin(q)))
 if a.check and(HERE/'latest-verification.json').exists():
  latest=rd(HERE/'latest-verification.json');q=W/latest['path'];need(pin(q)==latest,'Canonical standalone receipt bytes');r=rd(q);need(r['passed'],'Standalone audit passed')
  for n,v in r['source_files'].items():need(pin(HERE/n)==v,'Current source pin '+n)
  for mode,row in r['modes'].items():
   need(inspect(W/row['actual_ELF']['object']['path'],plan)==row['actual_ELF'],'Actual opaque unit readback')
   for bad in row['negative_cases']:
    path=W/bad['path'];need(sha(path.read_bytes())==bad['sha256'],'Actual mutant unchanged')
    try:inspect(path,plan)
    except(AssertionError,ValueError):pass
    else:raise AssertionError('Retained mutant unexpectedly accepted')
  if(HERE/'final-audit.json').exists():
   seal=rd(HERE/'final-audit.json');need(seal['passed']and seal['sealed'],'Completed seal')
   for v in seal['members']:
    b=(HERE/v['path']).read_bytes();need(len(b)==v['bytes']and sha(b)==v['sha256'],'Actual seal member')
 print(json.dumps(dict(passed=True,readonly=a.check,spans=10,opaque_image_bytes=95,unit_code_bytes=0,unit_UND=0,unit_RELA=0,compiled=a.compile)))
if __name__=='__main__':main()
