"""Compile/parse data-only objects; no linking, target execution or emulator."""
from pathlib import Path
import argparse, hashlib, json, runpy, struct, subprocess, sys, uuid
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
CLANG=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=p.relative_to(W).as_posix()if p.is_relative_to(W)else str(p),bytes=len(b),sha256=sha(b))
def rd(p):return json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
need(sha(READER.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pinned ELF reader')
ELF=runpy.run_path(str(READER))['ELF32']
def inspect(path,sections):
 e=ELF(path);need(e.kind==1,'RV32 ET_REL data component')
 alloc=[s for s in e.sections if s['flags']&2 and s['size']]
 need(len(alloc)==21 and{s['name']for s in alloc}=={s['name']for s in sections},'Exactly21 real allocated data sections')
 need(not e.und() and not e.relocations,'Zero UND and zero relocation records')
 defs=[s for s in e.symbols if s['name']and s['binding']in(1,2)and s['index']]
 need(len(defs)==21 and {s['name']for s in defs}=={s['symbol']for s in sections},'Exactly21 private definitions, no alias/ABS/weak extra')
 for row in sections:
  s=e.bysection[row['name']];sym=e.symbol(row['symbol'])
  need((s['type'],s['flags'],s['size'],s['align'])==(1,2,row['bytes'],1),'Exact readonly data size/type/alignment')
  need(s['data']==bytes.fromhex(row['raw_hex']) and sha(s['data'])==row['sha256'],'Every emitted byte is original source')
  need((sym['index'],sym['value'],sym['type'],sym['size'],sym['binding'],sym['other'])==(s['index'],0,1,row['bytes'],1,0),'Exact section-backed private OBJECT')
 need(sum(s['size']for s in alloc)==285,'Exactly285 source bytes')
 return dict(object=pin(path),kind=e.kind,machine=243,allocated_sections=21,RO_bytes=285,code_bytes=0,RELA=0,UND=0,globals=[dict(name=s['name'],elf_type=s['type'],size=s['size'],section=e.sections[s['index']]['name'],offset=s['value'])for s in defs])
def negatives(path,sections,folder):
 e=ELF(path);row=sections[0];sym=e.symbol(row['symbol']);s=e.bysection[row['name']];out=[]
 for case in('ABS_OBJECT','FUNC_type','NOTYPE_instead_OBJECT','wrong_size','wrong_offset','weak_definition','hidden','writable','alignment2','source_byte','extra_global','UND','record_pointer_word','null_word','added_R32'):
  b=bytearray(e.raw);at=sym['record_offset'];sh=struct.unpack_from('<I',b,32)[0]
  if case=='ABS_OBJECT':struct.pack_into('<I',b,at+4,row['originalVA']);struct.pack_into('<H',b,at+14,0xfff1)
  elif case=='FUNC_type':b[at+12]=0x12
  elif case=='NOTYPE_instead_OBJECT':b[at+12]=0x10
  elif case=='wrong_size':struct.pack_into('<I',b,at+8,row['bytes']+1)
  elif case=='wrong_offset':struct.pack_into('<I',b,at+4,1)
  elif case=='weak_definition':b[at+12]=0x21
  elif case=='hidden':b[at+13]=2
  elif case=='writable':struct.pack_into('<I',b,sh+s['index']*40+8,3)
  elif case=='alignment2':struct.pack_into('<I',b,sh+s['index']*40+32,2)
  elif case=='source_byte':b[s['offset']]^=1
  elif case=='extra_global':
   t=next(x for x in e.symbols if x['name']and x['binding']==0 and x['index']);b[t['record_offset']+12]=(1<<4)|t['type']
  elif case=='UND':struct.pack_into('<H',b,at+14,0)
  elif case in('record_pointer_word','null_word'):
   rec=e.bysection['.rodata.tsl9v4160.retained_data_19de0'];b[rec['offset']+(4 if case=='null_word'else 0)]^=1
  else:
   spare=e.bysection['.comment'];need(spare['size']>=12,'Space for well-formed actual extra R32')
   st=next(x for x in e.sections if x['type']==2)
   struct.pack_into('<I',b,sh+spare['index']*40+4,4);struct.pack_into('<I',b,sh+spare['index']*40+20,12)
   struct.pack_into('<II',b,sh+spare['index']*40+24,st['index'],s['index']);struct.pack_into('<I',b,sh+spare['index']*40+36,12)
   struct.pack_into('<IIi',b,spare['offset'],0,1,0)
  p=folder/('COUNTERCASE-'+case+'.o');p.write_bytes(b)
  try:inspect(p,sections)
  except (AssertionError,ValueError)as error:reason=str(error)
  else:raise AssertionError('Actual ELF counterexample accepted: '+case)
  out.append(dict(case=case,**pin(p),rejected_by_same_inspector=True,reason=reason))
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',type=Path);a=ap.parse_args()
 replay=subprocess.run([sys.executable,'-X','utf8','-B',str(HERE/'generate-native.py'),'--check'],capture_output=True,timeout=30);need(replay.returncode==0,'Byte-exact source/proof replay')
 sections=rd(HERE/'sections.json');names=['src/retained_data_native.c','src/retained_data_native.h','sections.json','sections-origin.json','generate-native.py','audit-native.py'];pins={n:pin(HERE/n)for n in names}
 if a.check:
  r=rd(a.check);need(r['passed']and r['source_files']==pins,'Current compile audit pins')
  for mode,row in r['modes'].items():
   p=W/row['actual_ELF']['object']['path'];need(inspect(p,sections)==row['actual_ELF'],'Actual retained data object readback')
   for n in row['negative_cases']:
    p=W/n['path'];need(sha(p.read_bytes())==n['sha256'],'Retained actual ELF negative bytes')
    try:inspect(p,sections)
    except (AssertionError,ValueError):pass
    else:raise AssertionError('Actual counterexample unexpectedly accepted')
  print(json.dumps(dict(passed=True,readonly=True,receipt=pin(a.check))));return
 need(not(HERE/'final-audit.json').exists(),'Sealed component cannot mutate')
 folder=HERE/'build'/uuid.uuid4().hex;folder.mkdir(parents=True);modes={}
 flags=['--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror']
 for mode,lang,std in(('c','c','c11'),('cpp','c++','c++17')):
  dest=folder/mode;dest.mkdir();op=dest/'retained-data.o';cmd=[str(CLANG)]+flags+['-x',lang,'-std='+std,'-c',str(HERE/'src/retained_data_native.c'),'-o',str(op)]
  p=subprocess.run(cmd,capture_output=True,timeout=60);(dest/'compile.log').write_bytes(p.stdout+p.stderr);need(p.returncode==0,'Data-only compilation '+mode)
  modes[mode]=dict(command=cmd,actual_ELF=inspect(op,sections),negative_cases=negatives(op,sections,dest))
 need(modes['c']['actual_ELF']['object']['sha256']==modes['cpp']['actual_ELF']['object']['sha256'],'Actual C11/C++17 byte equality')
 r=dict(schema='ID2966-retained-data-standalone-compile-audit-v1',passed=True,source_files=pins,ELF_reader=pin(READER),compiler=pin(CLANG),modes=modes,baseline_link_performed=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False)
 rp=folder/'verification.json';rp.write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');(HERE/'latest-verification.json').write_text(json.dumps(pin(rp),indent=2)+'\n',encoding='utf8')
 print(json.dumps(dict(passed=True,receipt=pin(rp),sections=21,bytes=285,actual_negative_cases_per_language=15)))
if __name__=='__main__':main()
