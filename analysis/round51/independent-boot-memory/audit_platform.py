"""R51 independent21-object compile/link and C790 symbol correction, no target execution."""
import ast,collections,hashlib,json,pathlib,struct,subprocess,uuid
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';SRC=OWN/'platform-baseline/src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';UNIT=OWN/'unit-evidence.json';REVIEW=FH/'forty-sixth-round/independent-rf-init/review_bindings.py';PRIOR=FH/'fiftieth-round/independent-ble-framing/platform-evidence.json';OLD_REVIEW=FH/'fortieth-round/independent-scheduler-runtime/audit_native.py';ENTRY_HELPER=FH/'thirty-sixth-round/independent-init/audit_platform.py';ALIAS_HELPER=FH/'forty-first-round/independent-rtc-startup/audit_alias.py';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe';RED=False
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
prior=json.loads(PRIOR.read_text('utf-8'));u=json.loads(UNIT.read_text('utf-8'));assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)] and sha(REVIEW)==u['source_sha256'][str(REVIEW)]
for p in (OLD_REVIEW,ENTRY_HELPER,ALIAS_HELPER):assert sha(p)==prior['source_sha256'][str(p)]
for p,names in [(HELPER,('cstr','elf','sym','body')),(OLD_REVIEW,('norm','displacement','compact')),(REVIEW,('review',)),(ENTRY_HELPER,('mepc',)),(ALIAS_HELPER,('visibility',))]:
 ds=[x for x in ast.parse(p.read_text('utf-8')).body if isinstance(x,ast.FunctionDef) and x.name in names];assert len(ds)==len(names);exec(compile(ast.Module(body=ds,type_ignores=[]),str(p),'exec'),globals())
manifest=json.loads((OWN/'platform-baseline-manifest.json').read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,HELPER,PIN,UNIT,REVIEW,PRIOR,OLD_REVIEW,ENTRY_HELPER,ALIAS_HELPER,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';raw=bytearray(BIN.stat().st_size);ur=u['runs'][0]['review'];SPECS=[(c['function'],int(c['start'],16),int(c['end_exclusive'],16)) for c in ur['body_checks']];META={n:{'calls':[],'pairs':[]} for n,_,_ in SPECS};DEEP=set()
with BIN.open('rb') as f:
 for n,lo,hi in SPECS:f.seek(lo-0x8000);raw[lo-0x8000:hi-0x8000]=f.read(hi-lo)
for c in ur['call_proofs']:META[c['caller']]['calls'].append({'va':int(c['site'],16),'width':c['width'],'target_va':int(c['original_target'],16),'symbol':c['target'],'defined':True,'rd':c['rd']})
for p in ur['PC_pair_proofs']:META[p['function']]['pairs'].append({'hi':int(p['hi'],16),'lo':int(p['lo'],16),'identity':int(p['original_identity'],16),'kind':p['kind'],'symbol':p['target'],'defined':False,'target_addend':p['HI_addend']})
def vector_preservation(o,old,old_review):
 t=sym(o,'__tsl9_vector_table');sec=o['sections'][t['section']];assert t['type']==1 and t['size']==328 and sec['flags']&7==2 and sec['alignment']>=4 and body(o,t['name'])==body(old,t['name'])==bytes(328);rr=[r for r in o['relocations'] if r['section']==t['section'] and t['value']<=r['offset']<t['value']+328];assert len(rr)==62;slots=[]
 for record in old_review['slot_records']:
  index,origin,name=record[:3];r=[x for x in rr if x['offset']==t['value']+index*4];assert len(r)==1;r=r[0];target=sym(o,name);assert r['type']==1 and r['defined'] and r['symbol_section']==target['section'] and r['symbol_value']+r['addend']==target['value'] and target['type']==2;slots.append([index,origin,name,r['symbol'],r['symbol_section'],r['symbol_value'],r['addend']])
 primitives=[]
 for name,origin,length,literal,passed in old_review['primitive_checks']:assert passed and body(o,name)==bytes.fromhex(literal)==body(old,name);primitives.append([name,origin,length,literal,True])
 entry=sym(o,'tsl9_image_entry');code=body(o,entry['name']);er=[r for r in o['relocations'] if r['section']==entry['section'] and r['offset']==entry['value']];assert len(code)==4 and int.from_bytes(code,'little')&4095==0x6f and len(er)==1 and er[0]['type']==17 and er[0]['symbol']=='tsl9_reset_entry' and er[0]['defined']
 return {'table_bytes':328,'observed_words':82,'zero_words':20,'pointer_relocations':62,'slot_records':slots,'primitive_checks':primitives,'primitive_failure_count':0,'image_entry_jal_x0':er[0],'original_vector_contents_reread':False,'prior_metadata_and_current_ELF_checked':True,'physical_placement_verified':False}
def relocation_preservation(o,old):
 def records(e):
  return sorted([[e['sections'][r['section']]['name'],r['offset'],r['type'],r['symbol'],e['sections'][r['symbol_section']]['name'] if r['symbol_section'] else '',r['symbol_value'],r['defined'],r['addend']] for r in e['relocations']])
 a=records(old);b=records(o);assert len(a)==len(b)==615;differences=[]
 for x,y in zip(a,b):
  if x==y:continue
  assert x[:3]==y[:3] and x[3]=='__tsl9_bridge_slots_c790' and y[3]=='__tsl9_config_records' and x[4:]==y[4:] and x[2]==23 and x[1]==32;differences.append({'old':x,'new':y})
 assert len(differences)==1
 return {'records':615,'identical':614,'only_change':differences,'normalized_records_sha256':hashlib.sha256(json.dumps(b,separators=(',',':')).encode()).hexdigest()}
def binding_proofs(o):
 proofs=[]
 for caller,off,target,origin in [('tsl9_entry_can_consume_12a68',88,'tsl9_runtime_unported_82c8','12AC0'),('tsl9_runtime_unported_82c8',150,'tsl9_ble_frame_8cfa','835E')]:
  c=sym(o,caller);t=sym(o,target);rr=[r for r in o['relocations'] if r['section']==c['section'] and r['offset']==c['value']+off];assert len(rr)==1;r=rr[0];assert r['type']==17 and r['defined'] and t['type']==2 and r['symbol_section']==t['section'] and r['symbol_value']+r['addend']==t['value'] and int.from_bytes(body(o,caller)[off:off+4],'little')&4095==0xef;proofs.append({'caller':caller,'site':origin,'target':target,'width':4,'rd':1,'actual_defined':True,'relocation':r})
 assert not any(s['name']=='__tsl9_bridge_slots_c790' for s in o['symbols']);cfg=sym(o,'__tsl9_config_records');assert not cfg['section'];refs=[]
 for owner,off,origin in [('tsl9_runtime_unported_82c8',32,'82E8'),('tsl9_runtime_unported_14a54',10,'14A5E')]:
  s=sym(o,owner);r=[r for r in o['relocations'] if r['section']==s['section'] and r['offset']==s['value']+off];assert len(r)==1 and r[0]['type']==23 and r[0]['symbol']=='__tsl9_config_records' and not r[0]['defined'] and r[0]['addend']==0;refs.append({'owner':owner,'HI':origin,'origin':'2000C790','relocation':r[0]})
 return {'call_proofs':proofs,'same_existing_UND_config_identity':refs,'allocated_alias_or_struct_proved':False}
NAMES=['startup_clock','target_reset','target_irq','target_vectors','target_events','target_peripherals','target_runtime_entry','target_board_init','target_scheduler_gpio','target_config_storage','target_ble_platform','target_ble_services','target_rf_runtime','target_rf_queue','target_can_transmit','target_bus_init','target_rf_timer','target_can_filters','target_settings_load','target_feature_init','target_bridge_frame'];base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[]
for lang in ('c','cpp'):
 build=OWN/('native-platform-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);objects=[]
 for name in NAMES:
  out=build/(name+'.o');cmd=[str(CLANG),*flags,'-c',str(SRC/(name+'.c')),'-o',str(out)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;objects.append(elf(out))
 old_run=next(r for r in prior['runs'] if r['language']==lang);unit=next(r for r in u['runs'] if r['language']==lang);unchanged=[]
 for now,previous in zip(objects[:20],old_run['objects']):assert now['sha256']==previous['sha256'];unchanged.append(pathlib.Path(now['path']).stem)
 assert len(unchanged)==20 and objects[20]['sha256']!=old_run['objects'][20]['sha256'] and objects[20]['sha256']==unit['raw_object']['sha256']
 out=build/'image-platform.o';cmd=[str(LINK),'-r','--no-relax',*[x['path'] for x in objects],'-o',str(out)];subprocess.run(cmd,capture_output=True,text=True,check=True);o=elf(out);old=elf(pathlib.Path(old_run['platform']['path']));assert old['sha256']==old_run['platform']['sha256'];expected=set(old['undefined'])-{'__tsl9_bridge_slots_c790'};assert len(expected)==54 and set(o['undefined'])==expected and set(o['exports'])==set(old['exports']) and len(o['exports'])==56 and len(o['relocations'])==615 and not o['writable_allocated']
 aliases={n for n in old['exports'] if visibility(old,n)==2};assert len(aliases)==15 and all(visibility(o,n)==visibility(old,n) for n in o['exports']);preserved=[];preserved_aliases=[]
 for s in old['symbols']:
  if s['type']==2 and s['size']:
   t=sym(o,s['name']);assert t['type']==2 and t['size']==s['size'] and body(o,t['name'])==body(old,s['name']);(preserved_aliases if s['name'] in aliases else preserved).append(s['name'])
 assert len(preserved)==229 and len(preserved_aliases)==15 and len([s for s in o['symbols'] if s['type']==2 and s['size']])==244
 oldro=[s for s in old['symbols'] if s['type']==1 and s['size']];newro=[s for s in o['symbols'] if s['type']==1 and s['size']];assert {(s['name'],s['size']) for s in oldro}=={(s['name'],s['size']) for s in newro} and sum(s['size'] for s in oldro)==353 and all(body(o,s['name'])==body(old,s['name']) for s in oldro)
 sections={sym(o,n)['section'] for n,_,_ in SPECS};view=dict(o);view['relocations']=[r for r in o['relocations'] if r['section'] in sections];nr=review(view);assert nr['failure_count']==0 and nr['code_bytes']==470;nr['native_semantics_reused_from_R50']=True
 vr=vector_preservation(o,old,old_run['vector_review']);mr=mepc(o);links=binding_proofs(o);relo=relocation_preservation(o,old);assert not sym(o,'__tsl9_settings_default_1a334')['section'];ad=sym(o,'tsl9_ble_advertising_19a84');assert ad['size']==13
 runs.append({'language':lang,'compiler':str(CLANG),'flags':flags,'compile_sources':[str(SRC/(n+'.c')) for n in NAMES],'compile_recipe':['COMPILER','FLAGS','-c','SOURCE','-o','OBJECT'],'link_command':cmd,'objects':[compact(x) for x in objects],'platform':compact(o),'public_defined_count':41,'hidden_shared_alias_count':15,'bridge_frame_review':nr,'original_call_and_config_bindings':links,'prior_R50_physical_function_bodies_preserved':preserved,'prior_R50_hidden_alias_bodies_preserved':preserved_aliases,'prior_twenty_raw_objects_unchanged':unchanged,'changed_raw_container_only':['target_bridge_frame'],'all_prior_readonly_objects_preserved':True,'readonly_total_bytes':353,'no_new_allocated_nonexecutable_or_writable_data':True,'reset_MEPC_entry_proof':mr,'vector_review':vr,'relocation_preservation':relo,'remaining_layout_data':sorted(x for x in expected if x.startswith('__tsl9_')),'remaining_unported_or_callback_callees':sorted(x for x in expected if not x.startswith('__tsl9_')),'stack_usage':[{'path':str(p),'sha256':sha(p)} for p in build.glob('*.su')]})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R51-independent-C790-corrected-native-platform','passed':True,'compiled_this_run':True,'source_sha256':before,'unchanged':True,'runs':runs,'initialized_data_or_original_table_contents_read':False,'only_original_binary_code_spans_inspected':['82C8..8386','8CFA..8E12'],'original_vector_metadata_from_sealed_R50_receipt':True,'physical_ROM_ABI_layout_or_stack_proved':False,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'protected_constant_contents_accessed':False,'protected_constant_single_hash_computed':False,'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
