"""Compile-only independent RTC/event body and symbolic JAL audit."""
import ast,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';BASELINE='--baseline' in sys.argv;SNAP=OWN/('red-baseline' if BASELINE else 'green-baseline');SRC=SNAP/'src'
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PRIOR=FH/'thirty-third-round/independent-native/final-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prior=json.loads(PRIOR.read_text('utf-8'));expected_helper=prior['source_sha256'][str(HELPER)];assert sha(HELPER)==expected_helper
defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
manifest=json.loads((OWN/('red-baseline-manifest.json' if BASELINE else 'green-baseline-manifest.json')).read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,HELPER,PRIOR,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
raw=BIN.read_bytes();SPECS=[('tsl9_context_restore_irq',0x8440,0x848e),('tsl9_exti_5_9_irq',0x16d22,0x16d6e),('tsl9_rtc_alarm_irq',0x19928,0x19944),('tsl9_event_exti_clear_18bda',0x18bda,0x18be4),('tsl9_event_rtc_wait_18fc6',0x18fc6,0x18fd6),('tsl9_event_rtc_clear_core_18fd6',0x18fd6,0x18fea),('tsl9_event_rtc_clear_18fea',0x18fea,0x18fee)]
EDGES=[('tsl9_rtc_alarm_irq',0x19932,'tsl9_event_exti_clear_18bda',1),('tsl9_rtc_alarm_irq',0x19938,'tsl9_event_rtc_clear_18fea',1),('tsl9_rtc_alarm_irq',0x1993c,'tsl9_event_rtc_wait_18fc6',1),('tsl9_event_rtc_clear_18fea',0x18fea,'tsl9_event_rtc_clear_core_18fd6',0)]
PUBLIC={'tsl9_context_restore_irq','tsl9_exti_5_9_irq','tsl9_rtc_alarm_irq'}
def normalize(b,offsets):
 data=bytearray(b)
 for off in offsets:
  if off+4<=len(data):struct.pack_into('<I',data,off,struct.unpack_from('<I',data,off)[0]&0xfff)
 return bytes(data)
def review(o):
 checks=[];edge_records=[]
 for name,lo,hi in SPECS:
  b=body(o,name);expected=raw[lo-0x8000:hi-0x8000];offsets=[site-lo for caller,site,_,_ in EDGES if caller==name];s=sym(o,name);assert s['type']==2 and (s['bind']==1)==(name in PUBLIC) and o['sections'][s['section']]['flags']&7==6
  equal=len(b)==len(expected) and normalize(b,offsets)==normalize(expected,offsets);checks.append({'function':name,'original_start':hex(lo),'original_end_exclusive':hex(hi),'actual_bytes':len(b),'expected_bytes':len(expected),'actual_hex':b.hex(),'original_hex':expected.hex(),'JAL_offsets_normalized':offsets,'bytes_equal_except_JAL_immediates':equal})
 if all(x['bytes_equal_except_JAL_immediates'] for x in checks):
  assert len(o['relocations'])==4
  for caller,site,target,rd in EDGES:
   lo=next(lo for n,lo,_ in SPECS if n==caller);cs=sym(o,caller);ts=sym(o,target);rr=[r for r in o['relocations'] if r['section']==cs['section'] and r['offset']==cs['value']+site-lo];assert len(rr)==1;r=rr[0]
   assert r['type']==17 and r['defined'] and r['addend']==0 and r['symbol_section']==ts['section'] and r['symbol_value']==ts['value']
   word=struct.unpack_from('<I',body(o,caller),site-lo)[0];assert word&127==0x6f and (word>>7)&31==rd
   edge_records.append({'caller':caller,'original_site':hex(site),'target':target,'rd':rd,'relocation':r,'resolved_to_actual_defined_function':True})
  assert len({sym(o,name)['section'] for name,_,_ in SPECS})==7
 return {'body_checks':checks,'failure_count':sum(not x['bytes_equal_except_JAL_immediates'] for x in checks),'JAL_target_proofs':edge_records,'full_physical_IRQ_ABI_verified':False}
def compact(o):o.pop('symbols');o.pop('sections');return o
base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];fails=0
for lang in ['c','cpp']:
 build=OWN/('native-'+('red-' if BASELINE else 'green-')+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);obj=build/'target_events.o';cmd=[str(CLANG),*flags,'-c',str(SRC/'target_events.c'),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 unit=build/'events-unit.o';linkcmd=[str(LINK),'-r','--no-relax',str(obj),'-o',str(unit)];subprocess.run(linkcmd,capture_output=True,text=True,check=True);o=elf(unit);assert set(o['exports'])==PUBLIC and not o['undefined'] and not o['writable_allocated'];assert len(o['relocations'])==(0 if BASELINE else 4);r=review(o);fails+=r['failure_count'];runs.append({'language':lang,'commands':[cmd,linkcmd],'raw_object':compact(elf(obj)),'unit':compact(o),'review':r,'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R34-independent-native-event-IRQ-audit','phase':'red-frozen' if BASELINE else 'green-frozen','compiled':True,'passed':fails==0,'failed_body_checks':fails,'source_sha256':before,'unchanged':True,'runs':runs,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'native_bin':False,'final_image':False},separators=(',',':')))
sys.exit(1 if fails else 0)
