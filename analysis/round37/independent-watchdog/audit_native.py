"""Independent compile-only exact body audit, including two scoped leaves."""
import ast,collections,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';RED='--red' in sys.argv;PHASE='red' if RED else 'green';SRC=OWN/(PHASE+'-baseline')/'src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';STATIC=OWN/'static-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
manifest=json.loads((OWN/(PHASE+'-baseline-manifest.json')).read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,STATIC,HELPER,PIN,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';raw=BIN.read_bytes();can=json.loads(CAN.read_text('utf-8'))
SPECS=[('tsl9_runtime_unported_9a20',0x9a20,0x9ab0),('tsl9_runtime_unported_19490',0x19490,0x194b8),('tsl9_runtime_unported_9e66',0x9e66,0x9e8e),('tsl9_board_rcc_apb2_enable_18e78',0x18e78,0x18e96),('tsl9_board_rcc_apb1_enable_18e96',0x18e96,0x18eb4),('tsl9_board_rcc_apb2_reset_18eb4',0x18eb4,0x18ed2),('tsl9_board_rcc_apb1_reset_18ed2',0x18ed2,0x18ef0)];PUBLIC={n for n,_,_ in SPECS[:3]};BY_VA={lo:n for n,lo,hi in SPECS};META={};instruction_count=0
for name,lo,hi in SPECS:
 rows=[r for r in can if lo<=r['addr']<hi];cursor=lo;calls=[]
 for r in rows:
  assert r['addr']==cursor and raw[cursor-0x8000:cursor-0x8000+r['size']].hex()==r['bytes'];cursor+=r['size']
  if r.get('type')=='call':assert r['size']==4 and r['jump'] in BY_VA;calls.append({'va':r['addr'],'target_va':r['jump'],'target_symbol':BY_VA[r['jump']]})
  elif r.get('jump') is not None:assert lo<=r['jump']<hi
 assert cursor==hi;META[name]=calls;instruction_count+=len(rows)
assert sum(len(x) for x in META.values())==6 and instruction_count==120
def norm(b,o):
 w=int.from_bytes(b[o:o+4],'little');b[o:o+4]=(w&0xfff).to_bytes(4,'little');return w
def review(o):
 checks=[];proofs=[]
 for name,lo,hi in SPECS:
  s=sym(o,name);assert s['type']==2 and o['sections'][s['section']]['flags']&7==6;actual=bytearray(body(o,name));original=bytearray(raw[lo-0x8000:hi-0x8000]);length=len(actual)==hi-lo;ok=length;sites=[]
  for c in META[name]:
   off=c['va']-lo;ow=int.from_bytes(original[off:off+4],'little');assert ow&0xfff==0xef;v=((ow>>31)&1)*0x100000+((ow>>21)&0x3ff)*2+((ow>>20)&1)*0x800+((ow>>12)&255)*0x1000;v=v-0x200000 if v&0x100000 else v;assert c['va']+v==c['target_va'];rr=[r for r in o['relocations'] if r['section']==s['section'] and r['offset']==s['value']+off];passed=False
   if length and len(rr)==1:
    r=rr[0];t=sym(o,c['target_symbol']);aw=norm(actual,off);norm(original,off);passed=r['type']==17 and r['defined'] and t['section'] and r['symbol_section']==t['section'] and r['symbol_value']+r['addend']==t['value'] and aw&0xfff==ow&0xfff
   sites.append(off);ok=ok and passed;proofs.append({'caller':name,'original_site':hex(c['va']),'target':c['target_symbol'],'type':17,'rd':'ra','width':4,'verified':bool(passed)})
  rr=[r for r in o['relocations'] if r['section']==s['section'] and s['value']<=r['offset']<s['value']+s['size']]
  if not RED:assert sorted(r['offset']-s['value'] for r in rr)==sorted(sites)
  same=actual==original;ok=ok and same;checks.append({'function':name,'start':hex(lo),'end_exclusive':hex(hi),'expected_bytes':hi-lo,'actual_bytes':s['size'],'normalized_sha256':hashlib.sha256(actual).hexdigest(),'raw_bytes_exact_without_normalization':not META[name] and same,'nonrelocation_bytes_equal':same,'passed':bool(ok)})
 return {'body_checks':checks,'helper_JAL_proofs':proofs,'failure_count':sum(not c['passed'] for c in checks),'module_code_bytes':sum(c['actual_bytes'] for c in checks),'scoped_two_leaves_bytes':sum(c['actual_bytes'] for c in checks[1:3])}
def compact(o):return {k:v for k,v in o.items() if k not in ('symbols','sections','relocations')}|{'relocation_count':len(o['relocations']),'relocation_types':dict(collections.Counter(r['type'] for r in o['relocations']))}
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];fails=0
for lang in ('c','cpp'):
 build=OWN/('native-'+PHASE+'-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);obj=build/'target_board_init.o';cmd=[str(CLANG),*flags,'-c',str(SRC/'target_board_init.c'),'-o',str(obj)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;raw_object=elf(obj);out=build/'board-init-unit.o';link=[str(LINK),'-r','--no-relax',str(obj),'-o',str(out)];subprocess.run(link,capture_output=True,text=True,check=True);unit=elf(out);r=review(unit);fails+=r['failure_count'];assert set(unit['exports'])==PUBLIC and not unit['undefined'] and not unit['writable_allocated']
 if not RED:assert len(unit['relocations'])==6 and r['module_code_bytes']==344 and r['scoped_two_leaves_bytes']==80
 else:assert not unit['relocations'] and r['failure_count']==7
 runs.append({'language':lang,'compile_command':cmd,'link_command':link,'raw_object':compact(raw_object),'unit':compact(unit),'review':r,'all_unit_relocations':unit['relocations'],'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R37-independent-board-init-native-unit','phase':PHASE,'compiled':True,'passed':fails==0,'failed_body_checks':fails,'source_sha256':before,'unchanged':True,'runs':runs,'public_symbols':sorted(PUBLIC),'helper_names_stable_in_C_and_CPP':True,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'physical_timeout_verified':False,'MCU_identity_verified':False,'final_image':False,'native_bin':False},separators=(',',':')));sys.exit(1 if fails else 0)
