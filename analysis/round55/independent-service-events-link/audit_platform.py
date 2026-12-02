"""R55 independent23-object control bindings, RF alias and prior-body preservation."""
import ast,collections,hashlib,json,pathlib,struct,subprocess,uuid,sys
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';SRC=OWN/'platform-baseline/src';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';UNIT=OWN/'unit-evidence.json';REVIEW=OWN/'review_code.py';ALIAS_PROOF=OWN/'alias-evidence.json';STATIC=OWN/'static-evidence.json';PRIOR=FH/'fifty-fourth-round/independent-mode-link/platform-evidence.json';OLD_REVIEW=FH/'fortieth-round/independent-scheduler-runtime/audit_native.py';ENTRY_HELPER=FH/'thirty-sixth-round/independent-init/audit_platform.py';ALIAS_HELPER=FH/'forty-first-round/independent-rtc-startup/audit_alias.py';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');TOOLS=pathlib.Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin');CLANG=TOOLS/'clang.exe';LINK=TOOLS/'ld.lld.exe';RED=False
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
prior=json.loads(PRIOR.read_text('utf-8'));u=json.loads(UNIT.read_text('utf-8'));assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)] and sha(REVIEW)==u['source_sha256'][str(REVIEW)]
for p in (OLD_REVIEW,ENTRY_HELPER,ALIAS_HELPER):assert sha(p)==prior['source_sha256'][str(p)]
for p,names in [(HELPER,('cstr','elf','sym','body')),(OLD_REVIEW,('norm','displacement','compact')),(REVIEW,('review',)),(ENTRY_HELPER,('mepc',)),(ALIAS_HELPER,('visibility',))]:
 ds=[x for x in ast.parse(p.read_text('utf-8')).body if isinstance(x,ast.FunctionDef) and x.name in names];assert len(ds)==len(names);exec(compile(ast.Module(body=ds,type_ignores=[]),str(p),'exec'),globals())
NEW_ALIAS='tsl9_internal_rtc_select_1950c'
def alias_proof(o):
 a=sym(o,NEW_ALIAS);t=sym(o,'tsl9_rtc_startup_1950c');assert a['bind']==1 and a['type']==2 and visibility(o,NEW_ALIAS)==2 and a['section']==t['section'] and a['value']==t['value'] and a['size']==t['size']==6 and body(o,NEW_ALIAS)==body(o,t['name']);return {'alias':NEW_ALIAS,'body':t['name'],'bytes':6,'strong_GLOBAL_FUNC_HIDDEN_same_section_value_size_body':True}
if '--alias-probe' in sys.argv:
 o=elf(pathlib.Path(sys.argv[-1]));missing=not any(s['name']==NEW_ALIAS for s in o['symbols']);print(json.dumps({'passed':not missing,'missing_alias':NEW_ALIAS if missing else None,'proof':None if missing else alias_proof(o)}));sys.exit(1 if missing else 0)
manifest=json.loads((OWN/'platform-baseline-manifest.json').read_text('utf-8'));inputs=[pathlib.Path(x['copy']) for x in manifest['files']]+[BIN,HELPER,PIN,UNIT,REVIEW,ALIAS_PROOF,PRIOR,OLD_REVIEW,ENTRY_HELPER,ALIAS_HELPER,STATIC,PRODUCT,CLANG,LINK,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
for x in manifest['files']:assert sha(pathlib.Path(x['copy']))==x['sha256']
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';raw=bytearray(BIN.stat().st_size);ur=u['runs'][0]['review'];SPECS=[(c['function'],int(c['start'],16),int(c['end_exclusive'],16)) for c in ur['body_checks']];META={n:{'calls':[],'pairs':[]} for n,_,_ in SPECS};DEEP=set();PUBLIC=set(u['public_symbols'])
with BIN.open('rb') as f:
 for n,lo,hi in SPECS:f.seek(lo-0x8000);raw[lo-0x8000:hi-0x8000]=f.read(hi-lo)
for c in ur['call_proofs']:META[c['caller']]['calls'].append({'va':int(c['site'],16),'width':c['width'],'target_va':int(c['original_target'],16),'symbol':c['target'],'defined':c['target']!='tsl9_runtime_unported_15378','rd':c['rd']})
for p in ur['PC_pair_proofs']:META[p['function']]['pairs'].append({'hi':int(p['hi'],16),'lo':int(p['lo'],16),'identity':int(p['original_identity'],16),'kind':p['kind'],'symbol':p['target'],'defined':p['target_defined'],'target_type':2,'target_addend':p['HI_addend']})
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
  return {(e['sections'][r['section']]['name'],r['offset'],r['type']):[r['symbol'],e['sections'][r['symbol_section']]['name'] if r['symbol_section'] else '',r['symbol_value'],r['defined'],r['addend']] for r in e['relocations']}
 a=records(old);b=records(o);assert len(a)==822 and len(b)==878 and set(a)<=set(b);changes=[]
 for k,x in a.items():
  y=b[k]
  if x==y:continue
  assert k[2]==23 and x[0]==y[0] and x[0] in PUBLIC and not x[3] and y[3] and x[4]==y[4]==0
  changes.append({'site_key':k,'old':x,'new':y})
 assert changes and len(set(b)-set(a))==56
 return {'old_records':822,'old_unchanged':822-len(changes),'old_root_UND_to_real_definition':changes,'new_records':56,'normalized_records_sha256':hashlib.sha256(json.dumps(sorted([list(k)+v for k,v in b.items()]),separators=(',',':')).encode()).hexdigest()}
def incoming_bindings(o,old):
 proofs=[]
 for r in old['relocations']:
  if r['symbol'] not in PUBLIC or r['defined']:continue
  owners=[x for x in old['symbols'] if x['type']==2 and x['size'] and x['section']==r['section'] and x['value']<=r['offset']<x['value']+x['size']];assert len(owners)==1;c=sym(o,owners[0]['name']);t=sym(o,r['symbol']);off=r['offset']-owners[0]['value'];rr=[x for x in o['relocations'] if x['section']==c['section'] and x['offset']==c['value']+off];assert len(rr)==1;x=rr[0];assert x['type']==r['type']==23 and x['defined'] and x['symbol_section']==t['section'] and x['symbol_value']+x['addend']==t['value'];proofs.append({'caller':c['name'],'caller_offset':off,'target':t['name'],'actual_defined':True,'relocation':x})
 assert proofs;return proofs
NAMES=['startup_clock','target_reset','target_irq','target_vectors','target_events','target_peripherals','target_runtime_entry','target_board_init','target_scheduler_gpio','target_config_storage','target_ble_platform','target_ble_services','target_rf_runtime','target_rf_queue','target_can_transmit','target_bus_init','target_rf_timer','target_can_filters','target_settings_load','target_feature_init','target_bridge_frame','target_dispatch','target_dispatch_control','target_mode_setup','target_ble_service_events'];base=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-fstack-usage','-Oz','-Wall','-Wextra','-Werror'];runs=[]
for lang in ('c','cpp'):
 build=OWN/('native-platform-'+lang+'-'+uuid.uuid4().hex);build.mkdir();flags=base+(['-x','c','-std=c11'] if lang=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']);objects=[]
 for name in NAMES:
  out=build/(name+'.o');cmd=[str(CLANG),*flags,'-c',str(SRC/(name+'.c')),'-o',str(out)];r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr;objects.append(elf(out))
 old_run=next(r for r in prior['runs'] if r['language']==lang);unit=next(r for r in u['runs'] if r['language']==lang);unchanged=[]
 for now,previous in zip(objects[:24],old_run['objects']):
  name=pathlib.Path(now['path']).stem
  if name=='target_ble_services':assert now['sha256']!=previous['sha256']
  else:assert now['sha256']==previous['sha256'];unchanged.append(name)
 ar=json.loads(ALIAS_PROOF.read_text('utf-8'));ap_run=next(r for r in ar['runs'] if r['language']==lang and r['phase']=='alias-green');assert len(unchanged)==23 and objects[24]['sha256']==unit['raw_object']['sha256'] and objects[11]['sha256']==ap_run['raw_object']['sha256']

 out=build/'image-platform.o';cmd=[str(LINK),'-r','--no-relax',*[x['path'] for x in objects],'-o',str(out)];subprocess.run(cmd,capture_output=True,text=True,check=True);o=elf(out);old=elf(pathlib.Path(old_run['platform']['path']));assert old['sha256']==old_run['platform']['sha256'];expected=(set(old['undefined'])-PUBLIC)|{'tsl9_runtime_unported_15378','tsl9_runtime_unported_13156','tsl9_runtime_unported_13cc8'};assert len(expected)==120 and set(o['undefined'])==expected and set(o['exports'])==set(old['exports'])|PUBLIC|{NEW_ALIAS} and len(o['exports'])==79 and len(o['relocations'])==878 and not o['writable_allocated']
 aliases={n for n in old['exports'] if visibility(old,n)==2};assert len(aliases)==25 and all(visibility(o,n)==visibility(old,n) for n in old['exports']) and visibility(o,NEW_ALIAS)==2 and all(visibility(o,n)==0 for n in PUBLIC);preserved=[];preserved_aliases=[]
 for s in old['symbols']:
  if s['type']==2 and s['size']:
   t=sym(o,s['name']);assert t['type']==2 and t['size']==s['size'] and body(o,t['name'])==body(old,s['name']);(preserved_aliases if s['name'] in aliases else preserved).append(s['name'])
 assert len(preserved)==247 and len(preserved_aliases)==25 and len([s for s in o['symbols'] if s['type']==2 and s['size']])==280
 oldro=[s for s in old['symbols'] if s['type']==1 and s['size']];newro=[s for s in o['symbols'] if s['type']==1 and s['size']];assert {(s['name'],s['size']) for s in oldro}=={(s['name'],s['size']) for s in newro} and sum(s['size'] for s in oldro)==441 and sum(s['size'] for s in newro)==441 and all(body(o,s['name'])==body(old,s['name']) for s in oldro)

 sections={sym(o,n)['section'] for n,_,_ in SPECS};view=dict(o);view['relocations']=[r for r in o['relocations'] if r['section'] in sections];nr=review(view);assert nr['failure_count']==0 and nr['code_bytes']==992;nr['service_event_semantics_owned_by_peer']=True;assert len([r for r in o['relocations'] if r['type'] in (35,39)])==44
 vr=vector_preservation(o,old,old_run['vector_review']);mr=mepc(o);links=incoming_bindings(o,old);ap=alias_proof(o);relo=relocation_preservation(o,old);assert not sym(o,'__tsl9_settings_default_1a334')['section'];ad=sym(o,'tsl9_ble_advertising_19a84');assert ad['size']==13
 runs.append({'language':lang,'compiler':str(CLANG),'flags':flags,'compile_sources':[str(SRC/(n+'.c')) for n in NAMES],'compile_recipe':['COMPILER','FLAGS','-c','SOURCE','-o','OBJECT'],'link_command':cmd,'objects':[compact(x) for x in objects],'platform':compact(o),'public_defined_count':53,'hidden_shared_alias_count':26,'service_events_review':nr,'old_table_ADD_SUB_relocations_preserved':44,'incoming_root_bindings':links,'RTC1950C_alias_binding':ap,'standalone_alias_evidence':{'path':str(ALIAS_PROOF),'sha256':sha(ALIAS_PROOF),'runs_for_this_language':[(r['phase'],r['actual_exit']) for r in ar['runs'] if r['language']==lang]},'prior_R54_physical_function_bodies_preserved':preserved,'prior_R54_hidden_alias_bodies_preserved':preserved_aliases,'prior_twenty_three_raw_objects_unchanged':unchanged,'changed_raw_container_only':['target_ble_services'],'all_prior_readonly_objects_preserved':True,'readonly_total_bytes':441,'no_new_allocated_nonexecutable_or_writable_data':True,'reset_MEPC_entry_proof':mr,'vector_review':vr,'relocation_preservation':relo,'remaining_layout_data':sorted(x for x in expected if x.startswith('__tsl9_')),'remaining_unported_or_callback_callees':sorted(x for x in expected if not x.startswith('__tsl9_')),'stack_usage':[{'path':str(p),'sha256':sha(p)} for p in build.glob('*.su')]})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'));print(json.dumps({'schema':'R55-independent-service-events-native-platform','passed':True,'compiled_this_run':True,'source_sha256':before,'unchanged':True,'runs':runs,'initialized_data_or_original_table_contents_read':False,'only_original_binary_code_spans_inspected':[hex(lo)+'..'+hex(hi) for _,lo,hi in SPECS],'original_vector_metadata_from_sealed_R54_receipt':True,'physical_ROM_ABI_layout_or_stack_proved':False,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'protected_constant_contents_accessed':False,'protected_constant_single_hash_computed':False,'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
