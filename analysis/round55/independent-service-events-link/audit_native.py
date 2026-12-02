"""R55 independently compiled control unit; strict S/I pairs and direct-call bindings."""
import ast,collections,copy,hashlib,json,pathlib,struct,subprocess,sys,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';RED='--red' in sys.argv;PHASE='red' if RED else 'green';SRC=OWN/(PHASE+'-baseline')/'src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';STATIC=OWN/'static-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';JHELP=FH/'fortieth-round/independent-scheduler-runtime/audit_native.py';JPIN=FH/'fortieth-round/independent-scheduler-runtime/unit-evidence.json';REVIEW=OWN/'review_code.py';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p,pin,names in [(HELPER,PIN,('cstr','elf','sym','body')),(JHELP,JPIN,('norm','displacement','compact'))]:
 assert sha(p)==json.loads(pin.read_text('utf-8'))['source_sha256'][str(p)];defs=[n for n in ast.parse(p.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in names];assert len(defs)==len(names);exec(compile(ast.Module(body=defs,type_ignores=[]),str(p),'exec'),globals())
defs=[n for n in ast.parse(REVIEW.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name=='review'];assert len(defs)==1;exec(compile(ast.Module(body=defs,type_ignores=[]),str(REVIEW),'exec'),globals())
manifest=json.loads((OWN/(PHASE+'-baseline-manifest.json')).read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,CAN,STATIC,HELPER,PIN,JHELP,JPIN,REVIEW,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';static=json.loads(STATIC.read_text('utf-8'));raw=bytearray(BIN.stat().st_size)
NAMES=['tsl9_service_events_slot_10c16','tsl9_service_events_scan_10c48','tsl9_service_events_dispatch_111d2','tsl9_runtime_unported_112be','tsl9_service_events_pending_133fa','tsl9_service_events_enqueue_13af0','tsl9_runtime_unported_196b0'];SPECS=[(n,int(f['start'],16),int(f['end_exclusive'],16)) for n,f in zip(NAMES,static['functions'])];DEEP=set();BY_VA={lo:n for n,lo,hi in SPECS};PUBLIC={n for n in NAMES if n.startswith('tsl9_runtime_unported_')}
FUNCTIONS={0x15378:'tsl9_runtime_unported_15378',0x9102:'tsl9_internal_scheduler_register_9102',0x1950c:'tsl9_internal_rtc_select_1950c'}
DATA={0x2000bfc4:'__tsl9_ble_service_state_12',0x2000bfd0:'__tsl9_ble_service_state_24',0x2000bfe8:'__tsl9_ble_connections_36',0x2000c790:'__tsl9_config_records',0x13156:'tsl9_runtime_unported_13156',0x13cc8:'tsl9_runtime_unported_13cc8'};META={n:{'calls':[],'pairs':[]} for n in NAMES}
with BIN.open('rb') as f:
 for name,lo,hi in SPECS:f.seek(lo-0x8000);raw[lo-0x8000:hi-0x8000]=f.read(hi-lo)
for c in static['direct_edges']:
 target=int(c['target'],16);assert target in BY_VA|FUNCTIONS;META[BY_VA[int(c['function'],16)]]['calls'].append({'va':int(c['site'],16),'width':4,'target_va':target,'symbol':BY_VA.get(target,FUNCTIONS.get(target)),'defined':target in BY_VA,'rd':c['rd']})
for p in static['PC_pairs']:
 identity=int(p['original_identity'],16);base=int(p['symbolic_base'],16);assert base in DATA;META[BY_VA[int(p['function'],16)]]['pairs'].append({'hi':int(p['hi'],16),'lo':int(p['lo'],16),'kind':p['kind'],'identity':identity,'symbol':DATA[base],'defined':False,'target_addend':p['addend']})
assert sum(len(m['calls']) for m in META.values())==12 and sum(len(m['pairs']) for m in META.values())==22
def probes(o):
 tests=[];pair=next((n,p) for n,_,_ in SPECS for p in META[n]['pairs']);spair=next((n,p) for n,_,_ in SPECS for p in META[n]['pairs'] if p['kind']=='S');call=next((n,c) for n,_,_ in SPECS for c in META[n]['calls'] if c['defined'])
 for kind in ('wrong-HI-addend','wrong-LO-anchor','S-as-I-LO','wrong-local-JAL-addend','missing-local-JAL-fixup','duplicate-HI','UND-data-HI-as-defined'):
  m=copy.deepcopy(o);n,p=spair if kind=='S-as-I-LO' else pair;s=sym(m,n);start=next(lo for name,lo,hi in SPECS if name==n);hi=s['value']+p['hi']-start;lo=s['value']+p['lo']-start;hr=next(r for r in m['relocations'] if r['section']==s['section'] and r['offset']==hi);lr=next(r for r in m['relocations'] if r['section']==s['section'] and r['offset']==lo)
  if kind=='wrong-HI-addend':hr['addend']+=1
  elif kind=='wrong-LO-anchor':lr['symbol_value']+=2
  elif kind=='S-as-I-LO':lr['type']=24
  elif kind=='duplicate-HI':m['relocations'].append(copy.deepcopy(hr))
  elif kind=='UND-data-HI-as-defined':hr['defined']=True
  else:
   cn,c=call;cs=sym(m,cn);start=next(lo for name,lo,hi in SPECS if name==cn);site=cs['value']+c['va']-start
   if kind=='missing-local-JAL-fixup':m['relocations']=[r for r in m['relocations'] if not(r['section']==cs['section'] and r['offset']==site)]
   else:next(r for r in m['relocations'] if r['section']==cs['section'] and r['offset']==site)['addend']+=2
  try:r=review(m);rejected=r['failure_count']>0;mechanism='failed strict body/relocation proof'
  except AssertionError:rejected=True;mechanism='strict relocation cardinality assertion'
  assert rejected;tests.append({'kind':kind,'rejected':True,'mechanism':mechanism,'host_metadata_only':True})
 return tests

base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[];fails=0
for lang in ('c','cpp'):
 build=OWN/('native-'+PHASE+'-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);obj=build/'target_ble_service_events.o';cmd=[str(CLANG),*flags,'-c',str(SRC/'target_ble_service_events.c'),'-o',str(obj)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;raw_object=elf(obj);out=build/'service-event-unit.o';link=[str(LINK),'-r','--no-relax',str(obj),'-o',str(out)];subprocess.run(link,capture_output=True,text=True,check=True);o=elf(out);r=review(o);r['peer_service_semantics_reviewed']=r.pop('peer_Timer_semantics_reviewed');fails+=r['failure_count'];assert set(o['exports'])==PUBLIC and not o['writable_allocated'] and not [s for s in o['sections'] if s['size'] and s['flags']&2 and not s['flags']&4]
 if RED:assert not o['undefined'] and not o['relocations'] and r['failure_count']==7
 else:assert set(o['undefined'])==set(FUNCTIONS.values())|set(DATA.values()) and len(o['relocations'])==56 and r['code_bytes']==992 and r['deep_body_bytes']==0
 runs.append({'limited_host_negative_probes':[] if RED else probes(o),'language':lang,'compile_command':cmd,'link_command':link,'raw_object':compact(raw_object),'unit':compact(o),'review':r,'all_unit_relocations':o['relocations'],'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]} )
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R55-independent-service-events-native-unit','phase':PHASE,'compiled':True,'passed':fails==0,'failed_body_checks':fails,'source_sha256':before,'unchanged':True,'runs':runs,'public_symbols':sorted(PUBLIC),'standalone_external_function_identities':FUNCTIONS,'unallocated_data_and_opaque_callback_identities':DATA,'protected_constant_contents_accessed':False,'protected_constant_single_hash_computed':False,'deferred15378_13156_13CC8_bodies_decoded':False,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')));sys.exit(1 if fails else 0)
