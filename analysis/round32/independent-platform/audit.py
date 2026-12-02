"""Independent compile-only IRQ byte and platform closure audit. No target execution."""
import ast,hashlib,json,pathlib,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';MODEL=(OWN/'../model-root/experiments/tsl9-contract-model').resolve()
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';PRIOR=FH/'thirty-first-round/independent-native/final-evidence.json';HELPER=FH/'thirty-first-round/independent-native/audit.py';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
BASELINE='--baseline' in sys.argv;SOURCES=OWN/'red-baseline/src' if BASELINE else MODEL/'src'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Execute only generic parser function definitions from our sealed prior auditor.
# Its module body/compilation/target bytes are never executed by this extraction.
assert sha(HELPER)=='fd11e9777282d28d465fe63f171414846fbabdab938232b821472e70036cc87f'
tree=ast.parse(HELPER.read_text('utf-8'));definitions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','decode','elf')]
import re,struct
exec(compile(ast.Module(body=definitions,type_ignores=[]),str(HELPER),'exec'),globals())
inputs=[SOURCES/'target_irq.c',SOURCES/'target_irq.h',BIN,CAN,R2,CLANG,LINK,PRIOR,HELPER,PRODUCT,pathlib.Path(__file__).resolve()]
if not BASELINE:inputs += [MODEL/'src'/f'{n}.{e}' for n in ('startup_clock','target_reset') for e in ('c','h')]+[MODEL/'src/dnd_actions.h']
before={str(p):sha(p) for p in inputs};assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
raw=BIN.read_bytes();canonical=json.loads(CAN.read_text('utf-8'));prior=json.loads(PRIOR.read_text('utf-8'));original=[]
SPECS=[('tsl9_ble_bb_irq',0x18492,0x1849e,4),('tsl9_ble_lle_irq',0x8490,0x8516,64)]
for name,lo,hi,count in SPECS:
 rows=json.loads(subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {count} @ {lo}',str(BIN)],capture_output=True,text=True,check=True,timeout=30).stdout);cursor=lo;records=[];compared=0;missing=[]
 for x in rows:
  assert x['addr']==cursor and raw[cursor-0x8000:cursor-0x8000+x['size']].hex()==x['bytes'];same=[q for q in canonical if q['addr']==cursor]
  if same:
   assert all(same[0][k]==x[k] for k in ('size','bytes','opcode'));compared+=1
  else:missing.append(hex(cursor))
  records.append({'va':hex(cursor),'size':x['size'],'bytes':x['bytes'],'opcode':x['opcode']});cursor+=x['size']
 assert cursor==hi
 if name.endswith('lle_irq'):assert missing==['0x8490'] and compared==63
 else:assert not missing and compared==4
 b=raw[lo-0x8000:hi-0x8000];original.append({'name':name,'start':hex(lo),'end_exclusive':hex(hi),'bytes':len(b),'raw_hex':b.hex(),'sha256':hashlib.sha256(b).hexdigest(),'instructions':records,'canonical_matching_records':compared,'canonical_missing_entry_records':missing})
def body(o,name):
 s=next(x for x in o['symbols'] if x['name']==name);sec=o['sections'][s['section']];d=pathlib.Path(o['path']).read_bytes();return d[sec['offset']+s['value']:sec['offset']+s['value']+s['size']]
def irq_checks(o):
 checks=[]
 for expect in original:
  actual=body(o,expect['name']);checks.append({'function':expect['name'],'actual_bytes':len(actual),'expected_bytes':expect['bytes'],'actual_sha256':hashlib.sha256(actual).hexdigest(),'expected_sha256':expect['sha256'],'exact_original_bytes':actual.hex()==expect['raw_hex']})
 if all(x['exact_original_bytes'] for x in checks):
  bb=decode(body(o,'tsl9_ble_bb_irq'));lle=decode(body(o,'tsl9_ble_lle_irq'));bo=[r['opcode'] for r in bb];lo=[r['opcode'] for r in lle]
  assert bo==['lui a5, 0x20000','lw a5, 4(a5)','jalr a5','mret']
  regs=['ra','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6']
  assert lo[0]=='addi sp, sp, -128' and lo[1:30]==[f'sw {r}, {(i+1)*4}(sp)' for i,r in enumerate(regs)]
  assert lo[30:33]==['addi a1, gp, 384','lw a0, 0(a1)','jalr a0']
  assert lo[33:62]==[f'lw {r}, {(i+1)*4}(sp)' for i,r in enumerate(regs)] and lo[-2:]==['addi sp, sp, 128','mret']
 return checks
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];failures=0
for lang in ('c','cpp'):
 build=OWN/('native-'+('red-' if BASELINE else 'green-')+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);objects=[];commands=[]
 names=['target_irq'] if BASELINE else ['startup_clock','target_reset','target_irq']
 for n in names:
  src=SOURCES/(n+'.c') if n=='target_irq' else MODEL/'src'/(n+'.c');obj=build/(n+'.o');cmd=[str(CLANG),*flags,'-c',str(src),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stdout+p.stderr)
  commands.append(cmd);objects.append(elf(obj))
 irq=objects[-1];assert set(irq['exports'])=={'tsl9_ble_bb_irq','tsl9_ble_lle_irq'} and not irq['undefined'] and not irq['relocations'] and not irq['writable_allocated'];checks=irq_checks(irq);failures+=sum(not x['exact_original_bytes'] for x in checks)
 rec={'language':lang,'commands':commands,'irq_checks':checks,'objects':objects,'compiled':True}
 if not BASELINE:
  old=next(r for r in prior['runs'] if r['language']==lang)
  for name in ['startup_clock.c','startup_clock.h','target_reset.c','target_reset.h','dnd_actions.h']:
   oldsha=next(h for n,h in prior['source_sha256'].items() if n.replace('\\','/').endswith('/src/'+name));assert sha(MODEL/'src'/name)==oldsha
  for new,oldobj in zip(objects[:2],old['objects']):assert new['sha256']==oldobj['sha256'],'prior R31 raw object changed'
  combined_path=build/'platform.o';cmd=[str(LINK),'-r','--no-relax',*[x['path'] for x in objects],'-o',str(combined_path)];subprocess.run(cmd,capture_output=True,text=True,check=True);commands.append(cmd);combined=elf(combined_path)
  expected={'sc_init','sc_run','sc_native_init','tsl9_reset_entry','tsl9_ble_bb_irq','tsl9_ble_lle_irq'};assert set(combined['exports'])==expected and set(combined['undefined'])==set(old['bundle']['undefined']) and len(combined['relocations'])==21 and not combined['writable_allocated']
  assert all(r['defined'] or r['symbol'] in old['bundle']['undefined'] for r in combined['relocations'])
  irq_checks(combined)
  oldelf=elf(pathlib.Path(old['bundle']['path']));preserved=[]
  for sym in oldelf['symbols']:
   if sym['type']==2 and sym['size']:
    assert body(combined,sym['name'])==body(oldelf,sym['name']);preserved.append(sym['name'])
  rec['prior_R31_functions_preserved']=preserved;rec['bundle']=combined
 for obj in objects+([rec['bundle']] if 'bundle' in rec else []):obj.pop('symbols');obj.pop('sections')
 rec['stack_usage']=[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')];runs.append(rec)
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R32-independent-platform-native-audit','phase':'red-frozen-stub' if BASELINE else 'green-current','compiled':True,'passed':failures==0,'failed_original_byte_checks':failures,'source_sha256':before,'unchanged':True,'original':original,'runs':runs,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
sys.exit(1 if failures else 0)
