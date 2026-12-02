#!/usr/bin/env python3
"""Link two saved real caller sections to the AB68 C candidate, not a full graph."""
import argparse
import hashlib
from pathlib import Path
import runpy
import subprocess
import tempfile
import audit_saved_callers as audit
import caller_sites

HERE=Path(__file__).resolve().parent
SOURCE_SHA='d27b7e74fee4b2de737e53a21884c99179cb3d05e70c84301ba1dd7a1d4a481b'
LEAF=bytes.fromhex('17150020034505388280')

def need(ok,message):
 if not ok:raise ValueError(message)

def command(args,expect_success=True,expected_error=None):
 p=subprocess.run([str(x) for x in args],text=True,capture_output=True)
 need((p.returncode==0)==expect_success,'unexpected link/compile result: '+p.stderr)
 if expected_error:need(expected_error in p.stderr,'missing expected diagnostic: '+p.stderr)
 return p

def section(e,name):
 rows=[s for s in e.sections if s['name']==name]
 need(len(rows)==1,'section '+name)
 return e.data(rows[0])

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('bin',type=Path);p.add_argument('objects',type=Path);p.add_argument('parser',type=Path);p.add_argument('llvm_bin',type=Path)
 a=p.parse_args()
 image=a.bin.read_bytes();caller_sites.inspect(image)
 need(image[0xab68-0x8000:0xab68-0x8000+10]==LEAF,'original leaf')
 raw=audit.pinned(HERE/'candidate.c',SOURCE_SHA);source=raw.decode('utf-8')
 need(source.count('tsl9_ab68(void)')==1,'function anchor')
 source=source.replace('tsl9_ab68(void)','__tsl9v4160_call_ab68(void)')
 audit.pinned(a.parser,audit.PARSER_SHA);elf=runpy.run_path(str(a.parser))['ELF']
 clang=a.llvm_bin/'clang.exe';ld=a.llvm_bin/'ld.lld.exe'
 with tempfile.TemporaryDirectory(prefix='tsl9-ab68-real-callers-') as tmp:
  t=Path(tmp);src=t/'unit.c';obj=t/'unit.o';layout=t/'layout.ld';out=t/'out.elf'
  layout.write_text('''SECTIONS {
 .text.tsl9_ab68 0xab68 : { KEEP(*(.text.tsl9_ab68)) }
 .text.tsl9v4160.post_table_code_10288 0x10288 : { KEEP(*(.text.tsl9v4160.post_table_code_10288)) }
 .text.tsl9v4160.direct_followup_137c0 0x137c0 : { KEEP(*(.text.tsl9v4160.direct_followup_137c0)) }
}
''')
  for lang,std in (('c','c11'),('cpp','c++17')):
   paths=[]
   for name,digest,sec,off in audit.OBJECTS[:2]:
    path=a.objects/lang/name;audit.pinned(path,digest);audit.check(elf(path),sec,off,False);paths.append(path)
   for name,content,address in (('original',source,0x2000bee8),('wrong-address',source,0x2000bee9),('signed',source.replace('unsigned char tsl9_ab68_data','signed char tsl9_ab68_data'),0x2000bee8)):
    need(name!='signed' or content!=source,'mutation anchor')
    src.write_text(content,encoding='utf-8')
    command([clang,'--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-Oz','-fpic','-mno-relax','-ffreestanding','-fno-builtin','-x','c' if lang=='c' else 'c++','-std='+std,'-c',src,'-o',obj])
    # Ignore unresolved non-AB68 references in the large caller sections. Explicit
    # candidate-definition and final JAL checks below prevent confusing that
    # option with proof that all dependencies are satisfied.
    symbols=[s for s in elf(obj).symbols if s['name']=='__tsl9v4160_call_ab68' and s['index']!=0]
    need(len(symbols)==1,'candidate definition')
    command([ld,'--no-relax','--gc-sections','--unresolved-symbols=ignore-all','-T',layout,'--defsym',f'tsl9_ab68_data={address:#x}',*paths,obj,'-o',out])
    linked=elf(out);leaf=section(linked,'.text.tsl9_ab68')
    definitions=[s for s in linked.symbols if s['name']=='__tsl9v4160_call_ab68' and s['index']!=0]
    need(len(definitions)==1 and definitions[0]['value']==0xab68 and definitions[0]['size']==10,'linked candidate symbol')
    need((leaf==LEAF)==(name=='original'),name+' leaf comparison')
    if name=='original':
     command([ld,'--no-relax','--gc-sections','--unresolved-symbols=ignore-all','-T',layout,'--defsym',f'tsl9_ab68_data={address:#x}',*paths,obj,obj,'-o',out],False,'duplicate symbol: __tsl9v4160_call_ab68')
     print(lang,'duplicate owner rejected')
     # An independent leaf-only strict link avoids conflating the other two
     # caller sections' undefined dependencies with the required data symbol.
     only=t/'leaf-only.ld'
     only.write_text('SECTIONS { .text.tsl9_ab68 0xab68 : { KEEP(*(.text.tsl9_ab68)) } }\n')
     command([ld,'--no-relax','--gc-sections','-T',only,obj,'-o',out],False,'undefined hidden symbol: tsl9_ab68_data')
     command([ld,'--no-relax','--gc-sections','-T',only,'--defsym','tsl9_ab68_data=0x2000bee8',obj,'-o',out])
     need(section(elf(out),'.text.tsl9_ab68')==LEAF,'strict leaf-only positive link')
     print(lang,'strict leaf-only missing data rejected; defined data accepted')
    for pc,sec,start in ((0x10394,'.text.tsl9v4160.post_table_code_10288',0x10288),(0x13ac6,'.text.tsl9v4160.direct_followup_137c0',0x137c0)):
     data=section(linked,sec);call=data[pc-start:pc-start+4]
     need(caller_sites.decode_jal(pc,call)==0xab68,'linked JAL target')
     need(call==image[pc-0x8000:pc-0x8000+4],'linked JAL original bytes')
    print(lang,name,leaf.hex(),'two original calls match')
   for path,(_,digest,_,_) in zip(paths,audit.OBJECTS):audit.pinned(path,digest)
 audit.pinned(a.parser,audit.PARSER_SHA);audit.pinned(HERE/'candidate.c',SOURCE_SHA)
 print('LIMIT: saved caller sections and numeric witness only; other unresolved references ignored; not full graph or runtime')
if __name__=='__main__':main()
