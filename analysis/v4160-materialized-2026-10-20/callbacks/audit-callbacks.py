"""C11/C++17 RV32 compile, ELF roles, strict UND and byte-witness audit."""
from pathlib import Path
import hashlib,importlib.util,json,re,struct,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
P=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
LLVM=Path(r'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
SHA=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True;spec=importlib.util.spec_from_file_location('host_ELF',PARSER);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)


def inspect(path,plan,source):
 elf=host.ELF(path);assert elf.kind==1
 assert {s['name'] for s in elf.sections if s['flags']&2 and s['size']}=={s['name'] for s in plan['sections']}
 assert sum(s['size'] for s in elf.sections if s['flags']&2 and s['size'])==1812
 for s in plan['sections']:
  actual=elf.names[s['name']];assert actual['type']==1 and actual['size']==s['bytes'] and actual['addr']==0
  assert actual['data']==source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']] and SHA(actual['data'])==s['sha256']
 for s in plan['defined_symbols']:
  actual=elf.symbol[s['name']];assert actual['binding']==1 and actual['type']==s['elf_type'] and actual['size']==s['size'] and actual['value']==0
  assert elf.sections[actual['index']]['name']==s['section']
 assert not [s for s in elf.symbols if s['binding']==1 and s['index']==0xfff1]
 und={s['name'] for s in elf.symbols if s['name'] and s['index']==0};assert und==set(plan['expected_undefined_symbols'])
 rels={(r['section'],r['offset']):r for r in elf.relocs};assert len(rels)==len(elf.relocs)==len(plan['relocations'])
 for expected in plan['relocations']:
  actual=rels[(expected['section'],expected['offset'])]
  assert actual['type']==expected['type_number'] and host.normalized(elf,actual,plan)==expected['target_originalVA']+expected['addend']
 # Independent role coverage from original instructions, including nonreturning
 # loop backedge, tail-JAL, and own-anchor PCREL low operands.
 pairs=0;transfers=[]
 for s in plan['sections']:
  raw=elf.names[s['name']]['data'];off=0
  while off<len(raw):
   h=struct.unpack_from('<H',raw,off)[0];width=4 if h&3==3 else 2;pc=s['originalVA']+off;key=(s['name'],off)
   if width==4:
    word=struct.unpack_from('<I',raw,off)[0];op=word&127
    if op==0x17:
     low=struct.unpack_from('<I',raw,off+4)[0];assert low&127 in [3,0x13,0x23] and (low>>15)&31==(word>>7)&31
     imm=(((low>>25)<<5)|((low>>7)&31)) if low&127==0x23 else low>>20
     target=(pc+host.SX(word&0xfffff000,32)+host.SX(imm,12))&0xffffffff
     assert rels[key]['type']==23 and host.normalized(elf,rels[key],plan)==target
     lo=rels[(s['name'],off+4)];assert lo['type']==(25 if low&127==0x23 else 24) and host.normalized(elf,lo,plan)==pc;pairs+=1
    elif op==0x6f:assert rels[key]['type']==17;transfers.append(pc)
    elif op==0x63:assert rels[key]['type']==16;transfers.append(pc)
   else:
    q=h&3;f3=h>>13
    if q==1 and f3 in [1,5]:assert rels[key]['type']==45;transfers.append(pc)
    elif q==1 and f3 in [6,7]:assert rels[key]['type']==44;transfers.append(pc)
   off+=width
  assert off==len(raw)
 assert pairs==plan['PCREL_pair_count']==12 and len(transfers)==plan['total_direct_control_relocations']
 assert 51 not in {r['type'] for r in elf.relocs}
 for name in ['8614','8c82','9ad2','16f00','172b6']:
  alias=elf.symbol['__tsl9v4160_address_'+name];body=elf.symbol['__tsl9v4160_captured_body_'+name]
  assert alias['type']==0 and alias['size']==0 and alias['value']==0 and alias['index']==body['index'] and body['type']==2
 return elf


def main():
 assert (ROOT/'src/callback_native.c').is_file(),'Native materialized-callback implementation is not present yet'
 plan=json.loads((ROOT/'plan.json').read_text());source=P.read_bytes();assert SHA(source)==plan['source_firmware_sha256']
 cfgpath=ROOT/'cfg-review.json';assert SHA(cfgpath.read_bytes())==plan['CFG_review_sha256'];cfg=json.loads(cfgpath.read_text())
 assert cfg['passed'] and cfg['source']['sha256']==SHA(source) and cfg['total_captured_bytes']==1812 and not cfg['overlaps_with_baseline']
 assert SHA(Path(cfg['baseline_receipt']).read_bytes())==cfg['baseline_receipt_sha256']==plan['baseline_receipt_sha256']
 spans=[]
 for g in cfg['graphs']:
  e=g['captured_extent'];assert not g['unvisited_bytes_within_extent'] and not g['direct_edges_outside_bound']
  section=next(s for s in plan['sections'] if s['originalVA']==g['entry']);assert section['bytes']==e['bytes'] and section['sha256']==e['sha256']
  assert not [i for i in g['instructions'] if i['flow']=='unsupported_or_invalid' or 'invalid' in i['disassembly']]
  covered=set()
  for i in g['instructions']:
   extent=set(range(i['va'],i['va']+i['bytes']));assert not covered&extent;covered|=extent
   assert bytes.fromhex(i['raw_hex'])==source[i['va']-0x8000:i['va']-0x8000+i['bytes']]
  assert covered==set(range(e['original_va'],e['end_exclusive']));assert len(covered)==section['bytes']
  for old in cfg['existing_allocations'].values():assert max(e['original_va'],old['originalVA'])>=min(e['end_exclusive'],old['originalVA']+old['bytes'])
  for lo,hi in spans:assert max(e['original_va'],lo)>=min(e['end_exclusive'],hi)
  spans.append((e['original_va'],e['end_exclusive']))
 work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();obj=folder/'materialized-callback-native.o';commands=[]
  def run(argv,label,ok=True):
   p=subprocess.run([str(x) for x in argv],cwd=folder,capture_output=True,timeout=60);output=p.stdout+p.stderr
   (folder/(label+'.log')).write_bytes(output);commands.append(dict(argv=[str(x) for x in argv],exit=p.returncode,log_sha256=SHA(output)))
   assert (p.returncode==0)==ok,(label,output.decode('utf-8','replace'));return output
  run([LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/callback_native.c','-o',obj],'compile')
  elf=inspect(obj,plan,source)
  strict=folder/'strict-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict-final-link',False)
  assert not strict.exists() and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(plan['expected_undefined_symbols'])
  witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'address-witness-only')
  we=host.ELF(witness);assert we.kind==2 and {s['name'] for s in we.sections if s['flags']&2 and s['size']}=={s['name'] for s in plan['sections']}
  for s in plan['sections']:assert we.names[s['name']]['addr']==s['originalVA'] and we.names[s['name']]['data']==source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
  rejected=[]
  for tag in ['drop_control_relocation','PCREL_store_addend','opaque_alias_type']:
   bad=bytearray(elf.raw)
   if tag=='opaque_alias_type':
    sym=elf.symbol['__tsl9v4160_address_8614'];table=next(z for z in elf.sections if z['type']==2);ix=next(k for k,z in enumerate(elf.symbols) if z is sym)
    bad[table['offset']+ix*16+12]=(sym['binding']<<4)|2
   else:
    r=next(z for z in elf.relocs if z['type']==(25 if tag=='PCREL_store_addend' else 16));at=r['record_file_offset']
    if tag=='drop_control_relocation':info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,info&~255)
    else:struct.pack_into('<i',bad,at+8,r['addend']+4)
   p=folder/(tag+'.negative-fixture');p.write_bytes(bad)
   try:inspect(p,plan,source)
   except AssertionError:rejected.append(tag)
   else:raise AssertionError('Countercase accepted')
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),allocated_bytes=1812,relocations=len(plan['relocations']),undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_final_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),numeric_witness_is_firmware=False,countercases_rejected=rejected,commands=commands)
 assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
 result=dict(schema='ID2966-native-materialized-callback-audit-v1',passed=True,source_firmware_sha256=SHA(source),plan_sha256=SHA((ROOT/'plan.json').read_bytes()),host_ELF_parser_sha256=SHA(PARSER.read_bytes()),source_files={n:SHA((ROOT/n).read_bytes()) for n in ['src/callback_native.c','src/callback_native.h','component.ld','address-witness.ld','generate-callbacks.py','audit-callbacks.py','cfg-review.json']},tools={str(p):SHA(p.read_bytes()) for p in [LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,native_BIN=False,unknown_pointer_obligations_preserved=True,IRQ_extent_proved=False,source_types_or_IRQ_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
 (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,allocated_bytes=1812,sections=7,relocations=len(plan['relocations']),strict_UND=len(plan['expected_undefined_symbols']),C_CPP_identical=True,receipt=str(work/'verification.json'),native_BIN=False)))


if __name__=='__main__':main()
