"""Compile/inspect this module only. Never links or executes target firmware."""
import argparse,collections,hashlib,importlib.util,json,struct,subprocess,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
CLANG=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
def pin(p):return dict(path=p.resolve().relative_to(W).as_posix(),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
need(sha(READER.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pinned independent ELF parser')
s=importlib.util.spec_from_file_location('reachable_elf',READER);mod=importlib.util.module_from_spec(s);s.loader.exec_module(mod)
def inspect(path,plan):
 e=mod.ELF32(path);need(e.kind==1,'Actual RV32 ET_REL')
 sections={s['name']:s for s in plan['sections']}
 need({s['name']for s in e.sections if s['flags']&2 and s['size']}==set(sections),'Exact five real storage sections')
 for name,row in sections.items():
  sc=e.bysection[name]
  need((sc['type'],sc['flags'],sc['size'],sc['align'])==(1,row['flags'],row['bytes'],row['alignment']),'Actual section role/size/alignment')
  need(sha(sc['data'])==row['pre_relocation_sha256'],'Actual independently masked code/source bytes')
 defs=[s for s in e.symbols if s['name']and s['binding']in(1,2)and s['index']]
 need({s['name']for s in defs}=={s['name']for s in plan['defined_symbols']}and len(defs)==len(plan['defined_symbols']),'No extra GLOBAL/WEAK definitions or aliases')
 for row in plan['defined_symbols']:
  sym=e.symbol(row['name']);sc=e.bysection[row['section']];base=sections[row['section']]['originalVA']
  need((sym['index'],sym['value'],sym['size'],sym['type'],sym['binding'],sym['other'])==(sc['index'],row['originalVA']-base,row['size'],row['elf_type'],1,0),'Exact real private symbol role')
 und=e.und();need(und==set(plan['expected_undefined_symbols']),'Exact actual standalone external references')
 def address(sym):
  if sym['index']==0:
   need(sym['name']in plan['expected_undefined_symbols'],'Known external address');return plan['expected_undefined_symbols'][sym['name']]['originalVA']
  need(sym['index']!=0xfff1,'No ABS relocation target substitution')
  sc=e.sections[sym['index']];need(sc['name']in sections,'Actual relocation points into new real storage')
  return sections[sc['name']]['originalVA']+sym['value']
 actual=collections.Counter((r['section'],r['offset'],r['type'],(address(r['symbol'])+r['addend'])&0xffffffff)for r in e.relocations)
 expected=collections.Counter((r['section'],r['offset'],r['type_number'],(r['target_originalVA']+r['addend'])&0xffffffff)for r in plan['relocations'])
 need(actual==expected and len(e.relocations)==plan['total_semantic_RELA'],'Exact actual semantic RELA multiset')
 need(not any(r['type']in(35,39)for r in e.relocations),'No new relative-word relocations or duplicate fixed table')
 return dict(sha256=sha(e.raw),bytes=len(e.raw),machine=243,kind=e.kind,allocated_sections=len(sections),code_bytes=plan['code_bytes'],RO_bytes=plan['RO_bytes'],relocations=len(e.relocations),defined_global_symbols=[dict(name=s['name'],type=s['type'],size=s['size'],value=s['value'],section=e.sections[s['index']]['name'])for s in defs],undefined_symbols=sorted(und))
def rel_records(e):
 for sec in e.sections:
  if sec['type']!=4:continue
  for off in range(0,sec['size'],12):
   at,info,add=struct.unpack_from('<IIi',sec['data'],off)
   sym=e.tables[sec['link']][info>>8]
   yield dict(file_offset=sec['offset']+off,type=info&255,info=info,addend=add,symbol=sym,section=e.sections[sec['info']]['name'],offset=at)
def negative_cases(path,plan,folder):
 e=mod.ELF32(path);first=plan['defined_symbols'][0];sym=e.symbol(first['name']);section=e.bysection[first['section']]
 ro=next(s for s in plan['sections']if s['kind']=='RO');records=list(rel_records(e));out=[]
 for tag in ['same_numeric_ABS','code_FUNC_type','wrong_private_size','extra_global_alias','writable_code','code_bit','u16_data_bit','drop_RELA_kind','LOW_I_to_S','negative_addend_lost']:
  b=bytearray(e.raw);at=sym['record_offset']
  if tag=='same_numeric_ABS':struct.pack_into('<I',b,at+4,first['originalVA']);struct.pack_into('<H',b,at+14,0xfff1)
  elif tag=='code_FUNC_type':b[at+12]=0x12
  elif tag=='wrong_private_size':struct.pack_into('<I',b,at+8,2)
  elif tag=='extra_global_alias':
   local=next(s for s in e.symbols if s['name'].startswith('.L')and s['binding']==0 and 0<s['index']<0xff00);b[local['record_offset']+12]=0x10
  elif tag=='writable_code':struct.pack_into('<I',b,struct.unpack_from('<I',b,32)[0]+section['index']*40+8,7)
  elif tag=='code_bit':b[section['offset']]^=1
  elif tag=='u16_data_bit':b[e.bysection[ro['name']]['offset']]^=1
  elif tag=='drop_RELA_kind':r=records[0];struct.pack_into('<I',b,r['file_offset']+4,r['info']&~255)
  elif tag=='LOW_I_to_S':r=next(x for x in records if x['type']==24);struct.pack_into('<I',b,r['file_offset']+4,(r['info']&~255)|25)
  elif tag=='negative_addend_lost':r=next(x for x in records if x['addend']==-346);struct.pack_into('<i',b,r['file_offset']+8,0)
  p=folder/('COUNTERCASE-'+tag+'.o');p.write_bytes(b)
  try:inspect(p,plan)
  except AssertionError as error:reason=str(error)
  else:raise AssertionError('Actual ELF mutant accepted: '+tag)
  out.append(dict(case=tag,**pin(p),rejected_by_same_inspector=True,reason=reason))
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',type=Path);a=ap.parse_args();plan=read(HERE/'plan.json')
 proc=subprocess.run([sys.executable,'-X','utf8','-B',str(HERE/'generate-native.py'),'--check'],capture_output=True,timeout=60)
 need(proc.returncode==0,'Source/proof generator deterministic readonly replay')
 names=['src/reachable_code_native.c','src/reachable_code_native.h','plan.json','proof-pins.json','generate-native.py','audit-native.py']
 pins={n:pin(HERE/n)for n in names}
 if a.check:
  receipt=read(a.check);need(receipt['passed']and receipt['source_files']==pins,'Exact canonical receipt and current source pins')
  for mode,row in receipt['modes'].items():
   p=W/row['object']['path'];need(inspect(p,plan)==row['actual_ELF'],'Actual module unchanged')
   for neg in row['negative_cases']:
    np=W/neg['path'];need(sha(np.read_bytes())==neg['sha256'],'Actual negative retained')
    try:inspect(np,plan)
    except AssertionError:pass
    else:raise AssertionError('Previously rejected actual ELF now passes')
  print(json.dumps(dict(passed=True,readonly=True,receipt=pin(a.check))));return
 need(not(HERE/'final-audit.json').exists(),'Sealed native audit cannot mutate')
 work=HERE/'build'/uuid.uuid4().hex;work.mkdir(parents=True)
 flags=['--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror']
 modes={}
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();op=folder/'reachable-code.o';cmd=[str(CLANG)]+flags+['-x',lang,'-std='+std,'-c',str(HERE/plan['source']),'-o',str(op)]
  proc=subprocess.run(cmd,capture_output=True,timeout=60);(folder/'compile.log').write_bytes(proc.stdout+proc.stderr);need(proc.returncode==0,'Compile-only RV32 source: '+mode)
  actual=inspect(op,plan);neg=negative_cases(op,plan,folder)
  modes[mode]=dict(command=cmd,object=pin(op),actual_ELF=actual,negative_cases=neg)
 need(modes['c']['object']['sha256']==modes['cpp']['object']['sha256'],'C11/C++17 actual object byte equality')
 need(pins=={n:pin(HERE/n)for n in names},'No source changed during compile audit')
 receipt=dict(schema='reachable-native-standalone-compile-audit-v1',passed=True,source_files=pins,compiler=dict(path=str(CLANG),sha256=sha(CLANG.read_bytes())),modes=modes,baseline_link_performed=False,original_executed=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False)
 rp=work/'verification.json';rp.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
 (HERE/'latest-verification.json').write_text(json.dumps(pin(rp),indent=2)+'\n',encoding='utf8')
 print(json.dumps(dict(passed=True,receipt=pin(rp),modes=2,actual_negative_cases_per_mode=len(modes['c']['negative_cases']))))
if __name__=='__main__':main()
