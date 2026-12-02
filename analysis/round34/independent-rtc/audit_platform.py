"""Independent frozen five-component ELF proof; no native execution."""
import ast,collections,hashlib,json,pathlib,struct,subprocess,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';SRC=OWN/'platform-baseline/src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';PRIOR=FH/'thirty-third-round/independent-native/final-evidence.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';UNIT=OWN/'unit-evidence.json';UNIT_HELPER=OWN/'audit_native.py';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prior=json.loads(PRIOR.read_text('utf-8'));unit_receipt=json.loads(UNIT.read_text('utf-8'));assert sha(HELPER)==prior['source_sha256'][str(HELPER)] and sha(UNIT_HELPER)==unit_receipt['source_sha256'][str(UNIT_HELPER)]
for p,names in [(HELPER,('cstr','elf','sym','body','vector_review')),(UNIT_HELPER,('normalize','review'))]:
 defs=[n for n in ast.parse(p.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in names];exec(compile(ast.Module(body=defs,type_ignores=[]),str(p),'exec'),globals())
manifest=json.loads((OWN/'platform-baseline-manifest.json').read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,PRIOR,HELPER,UNIT,UNIT_HELPER,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
raw=BIN.read_bytes();assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';words=list(struct.unpack_from('<82I',raw,0x38))
KNOWN={0x8000:'tsl9_image_entry',0x18492:'tsl9_ble_bb_irq',0x8490:'tsl9_ble_lle_irq',0x8440:'tsl9_context_restore_irq',0x16d22:'tsl9_exti_5_9_irq',0x19928:'tsl9_rtc_alarm_irq'};UNPORTED={0x977c,0x12a34};defaults=sorted(set(words)-set(KNOWN)-UNPORTED-{0});assert len(defaults)==53
def symbol_for(v):return KNOWN.get(v,'tsl9_vector_unported_'+format(v,'x') if v in UNPORTED else 'tsl9_default_irq_'+format(v,'x'))
checks=unit_receipt['runs'][0]['review']['body_checks'];SPECS=[(x['function'],int(x['original_start'],16),int(x['original_end_exclusive'],16)) for x in checks];EDGES=[(x['caller'],int(x['original_site'],16),x['target'],x['rd']) for x in unit_receipt['runs'][0]['review']['JAL_target_proofs']];assert len(SPECS)==7 and len(EDGES)==4;PUBLIC={'tsl9_context_restore_irq','tsl9_exti_5_9_irq','tsl9_rtc_alarm_irq'}
NAMES=['startup_clock','target_reset','target_irq','target_vectors','target_events'];base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[]
def compact(o,keep=False):
 o['relocation_count']=len(o['relocations']);o['relocation_types']=dict(collections.Counter(r['type'] for r in o['relocations']));o.pop('symbols');o.pop('sections')
 if not keep:o.pop('relocations')
 return o
for lang in ['c','cpp']:
 build=OWN/('native-platform-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);objects=[];commands=[]
 for name in NAMES:
  obj=build/(name+'.o');cmd=[str(CLANG),*flags,'-c',str(SRC/(name+'.c')),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stdout+p.stderr)
  commands.append(cmd);objects.append(elf(obj))
 old=next(r for r in prior['runs'] if r['language']==lang);ur=next(r for r in unit_receipt['runs'] if r['language']==lang)
 for new,previous in zip(objects[:3],old['objects'][:3]):assert new['sha256']==previous['sha256']
 assert objects[4]['sha256']==ur['raw_object']['sha256']
 vector_path=build/'vectors-unit.o';cmd=[str(LINK),'-r','--no-relax',objects[3]['path'],'-o',str(vector_path)];subprocess.run(cmd,check=True,capture_output=True,text=True);commands.append(cmd);v=elf(vector_path);vr=vector_review(v);assert vr['primitive_failure_count']==0 and len(v['exports'])==2 and len(v['undefined'])==8 and len(v['relocations'])==63
 out=build/'image-platform.o';cmd=[str(LINK),'-r','--no-relax',*[o['path'] for o in objects],'-o',str(out)];subprocess.run(cmd,check=True,capture_output=True,text=True);commands.append(cmd);platform=elf(out);expected_exports=set(old['platform']['exports'])|PUBLIC;old_unported={symbol_for(x) for x in UNPORTED};expected_und={n for n in old['platform']['undefined'] if n.startswith('__tsl9_')}|old_unported
 assert len(expected_und)==9 and set(platform['undefined'])==expected_und and set(platform['exports'])==expected_exports and len(expected_exports)==11 and len(platform['relocations'])==88 and not platform['writable_allocated']
 assert all(r['defined'] or r['symbol'] in expected_und for r in platform['relocations']);pr=vector_review(platform)
 event_view=dict(platform);event_sections={sym(platform,n)['section'] for n,_,_ in SPECS};event_view['relocations']=[r for r in platform['relocations'] if r['section'] in event_sections];er=review(event_view);assert pr['primitive_failure_count']==er['failure_count']==0
 previous=elf(pathlib.Path(old['platform']['path']));preserved=[]
 for s in previous['symbols']:
  if s['type']==2 and s['size']:assert body(platform,s['name'])==body(previous,s['name']);preserved.append(s['name'])
 assert len(preserved)==67 and body(platform,'__tsl9_vector_table')==body(previous,'__tsl9_vector_table')==bytes(328)
 for va,name,n in [(0x18492,'tsl9_ble_bb_irq',12),(0x8490,'tsl9_ble_lle_irq',134)]:assert body(platform,name)==raw[va-0x8000:va-0x8000+n]
 # Keep the complete platform relocation and slot proof, avoid duplicate raw lists.
 excluded=event_sections|{sym(platform,'__tsl9_vector_table')['section'],sym(platform,'tsl9_image_entry')['section']};legacy=[r for r in platform['relocations'] if r['section'] not in excluded];assert len(legacy)==21
 rec={'language':lang,'compiler':str(CLANG),'flags':flags,'compile_recipe':['COMPILER','FLAGS','-c','SRC/MODULE.c','-o','OBJECT.path'],'compile_sources':[str(SRC/(n+'.c')) for n in NAMES],'link_commands':[c for c in commands if c[0]==str(LINK)],'objects':[compact(o) for o in objects],'vectors_unit':compact(v),'vectors_unit_summary':{k:x for k,x in vr.items() if k not in ('slot_records','primitive_checks')},'platform':compact(platform),'legacy_reset_clock_relocations':legacy,'vector_review':pr,'event_review':er,'prior_R33_function_bodies_preserved':preserved,'prior_vector_raw_bytes_preserved':True,'stack_usage':[{'path':str(p),'sha256':sha(p),'text':p.read_text('utf-8')} for p in build.glob('*.su')]};runs.append(rec)
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R34-independent-five-component-platform-audit','passed':True,'source_sha256':before,'unchanged':True,'runs':runs,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'native_bin':False,'final_image':False},separators=(',',':')))
