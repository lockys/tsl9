"""R55 pre-scope delivered ELF/source identity and incoming-address baseline; no compile."""
import ast,collections,hashlib,json,pathlib,struct
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';PRIOR=FH/'fifty-fourth-round/independent-mode-link';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');MANIFEST=PRODUCT/'export-manifest.json';VERIFY=PRODUCT/'verification-local.json';R54FINAL=PRIOR/'final-audit.json';R54PLATFORM=PRIOR/'platform-evidence.json';SNAP=PRIOR/'platform-baseline-manifest.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';HPIN=FH/'thirty-third-round/independent-native/final-evidence.json';ALIAS=FH/'forty-first-round/independent-rtc-startup/audit_alias.py'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
assert sha(R54FINAL)=='3260a737f7bd20a7e3655e046d1222a1a2549d1082af708ecd229f81096f3eee'
sealed=json.loads(R54FINAL.read_text('utf-8'));entry=next(x for x in sealed['package_files_excluding_generated_native_and_this_receipt'] if x['path']=='platform-evidence.json');assert sha(R54PLATFORM)==entry['sha256']
old=json.loads(R54PLATFORM.read_text('utf-8'));assert sha(HELPER)==json.loads(HPIN.read_text('utf-8'))['source_sha256'][str(HELPER)] and sha(ALIAS)==old['source_sha256'][str(ALIAS)]
for path,names in [(HELPER,('cstr','elf','sym','body')),(ALIAS,('visibility',))]:
 ds=[x for x in ast.parse(path.read_text('utf-8')).body if isinstance(x,ast.FunctionDef) and x.name in names];assert len(ds)==len(names);exec(compile(ast.Module(body=ds,type_ignores=[]),str(path),'exec'),globals())
inputs=[MANIFEST,VERIFY,R54FINAL,R54PLATFORM,SNAP,HELPER,HPIN,ALIAS,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
assert sha(MANIFEST)=='bd9038573c95426030f8ad3f42d9053986979c09507c3c841660a9dc10a6a772' and sha(VERIFY)=='113301b4659372b336ca3bdcdf8900cca6dfbcf8ea1c7fea9b518ab9af3f57d1'
m=json.loads(MANIFEST.read_text('utf-8'));assert m['round']==54 and len(m['files'])==305 and m['source_model_inputs']==218
for item in m['files']:
 p=(PRODUCT/item['file']).resolve();assert p.is_relative_to(PRODUCT) and p.stat().st_size==item['bytes'] and sha(p)==item['sha256']
snapshot=json.loads(SNAP.read_text('utf-8'));model=FH/'fifty-fourth-round/model-root/experiments/tsl9-contract-model';sourceproof=[]
for item in snapshot['files']:
 source=pathlib.Path(item['source']);copy=pathlib.Path(item['copy'])
 assert sha(source)==sha(copy)==item['sha256']
 if source.is_relative_to(model):
  delivered=PRODUCT/'experiments/tsl9-contract-model'/source.relative_to(model);assert sha(delivered)==item['sha256'];sourceproof.append({'R54_source':str(source),'snapshot':str(copy),'delivered':str(delivered),'sha256':item['sha256'],'bytes':item['bytes']})
assert len(sourceproof)==54
runs=[]
for run in old['runs']:
 out=elf(pathlib.Path(run['platform']['path']));assert out['sha256']==run['platform']['sha256'] and len(out['relocations'])==822 and len(out['undefined'])==119 and len(out['exports'])==76 and not out['writable_allocated']
 objects=[];functions=[];raw_names=set()
 for item in run['objects']:
  o=elf(pathlib.Path(item['path']));assert o['sha256']==item['sha256'];objects.append({'name':pathlib.Path(item['path']).stem,'path':item['path'],'bytes':o['bytes'],'sha256':o['sha256']})
  for s in o['symbols']:
   if s['type']!=2 or not s['size']:continue
   assert s['name'] not in raw_names;raw_names.add(s['name']);t=sym(out,s['name']);assert s['size']==t['size'] and body(o,s['name'])==body(out,t['name']) and visibility(o,s['name'])==visibility(out,t['name']);functions.append({'name':s['name'],'bytes':s['size'],'body_sha256':hashlib.sha256(body(out,s['name'])).hexdigest(),'bind':s['bind'],'visibility':visibility(out,t['name']),'preserved_from_raw_component':True})
 assert len(objects)==24 and len(functions)==272 and len({(s['section'],s['value'],s['size']) for s in out['symbols'] if s['type']==2 and s['size']})==247
 aliases=[x for x in functions if x['bind']==1 and x['visibility']==2];assert len(aliases)==25
 ro=[s for s in out['symbols'] if s['type']==1 and s['size']];assert sum(s['size'] for s in ro)==441
 table=sym(out,'__tsl9_vector_table');vector=[r for r in out['relocations'] if r['section']==table['section'] and table['value']<=r['offset']<table['value']+328];assert table['size']==328 and len(vector)==62 and body(out,table['name'])==bytes(328)
 for r in vector:
  assert r['type']==1 and r['defined'];target=sym(out,r['symbol']);assert target['type']==2 and r['symbol_section']==target['section'] and r['symbol_value']+r['addend']==target['value']
 incoming=[]
 for name,caller,hi,lo in [('tsl9_runtime_unported_112be','tsl9_runtime_unported_12388',0x124b4-0x12388,0x124b8-0x12388),('tsl9_runtime_unported_196b0','tsl9_runtime_unported_1986a',0x1987a-0x1986a,0x1987e-0x1986a)]:
  target=sym(out,name);owner=sym(out,caller);assert not target['section'];hr=[r for r in out['relocations'] if r['section']==owner['section'] and r['offset']==owner['value']+hi];lr=[r for r in out['relocations'] if r['section']==owner['section'] and r['offset']==owner['value']+lo];assert len(hr)==len(lr)==1;h,l=hr[0],lr[0];assert h['type']==23 and h['symbol']==name and not h['defined'] and h['addend']==0 and l['type']==24 and l['defined'] and l['symbol_section']==owner['section'] and l['symbol_value']+l['addend']==owner['value']+hi
  refs=[r for r in out['relocations'] if r['symbol']==name];assert len(refs)==1
  incoming.append({'target':name,'currently_defined':False,'caller':caller,'HI_offset':hi,'LO_offset':lo,'HI':h,'LO':l,'own_HI_anchor':True,'address_passed_to_indirect_provider':True,'direct_C_call_to_new_body':False,'provider_callback_ABI_or_retention_proved':False})
 leaf=sym(out,'tsl9_rtc_startup_1950c');code=body(out,leaf['name']);lr=[r for r in out['relocations'] if r['section']==leaf['section'] and leaf['value']<=r['offset']<leaf['value']+6];tail=sym(out,'tsl9_rtc_startup_18fee');assert leaf['bind']==0 and leaf['size']==6 and code[:2]==bytes.fromhex('0d45') and int.from_bytes(code[2:6],'little')&0xfff==0x6f and len(lr)==1 and lr[0]['type']==17 and lr[0]['offset']==leaf['value']+2 and lr[0]['defined'] and lr[0]['symbol_section']==tail['section'] and lr[0]['symbol_value']+lr[0]['addend']==tail['value']
 new_alias='tsl9_internal_rtc_startup_1950c';assert not any(s['name']==new_alias for s in out['symbols'])
 refs=[r for r in out['relocations'] if r['defined'] and r['symbol_section']==leaf['section'] and r['symbol_value']+r['addend']==leaf['value']];assert len(refs)==1
 irq=[x for x in functions if x['name'] in ('tsl9_ble_bb_irq','tsl9_ble_lle_irq')];assert {x['bytes'] for x in irq}=={12,134}
 runs.append({'language':run['language'],'platform':{'path':out['path'],'sha256':out['sha256'],'bytes':out['bytes'],'public':51,'hidden':25,'undefined':119,'relocations':822,'readonly_bytes':441},'raw_components':objects,'all_existing_FUNC_names':functions,'distinct_ELF_function_bodies':247,'FUNC_names':272,'existing_aliases':aliases,'all_readonly_objects':[{'name':s['name'],'bytes':s['size'],'sha256':hashlib.sha256(body(out,s['name'])).hexdigest()} for s in ro],'vector':{'bytes':328,'words':82,'zero_words':20,'type1_defined_references':62,'all_targets_FUNC':True},'IRQ':irq,'incoming':incoming,'1950C_shared_alias_candidate':{'existing_name':leaf['name'],'public_alias_proposed':new_alias,'currently_private':True,'bytes':6,'normalized_hex':code.hex(),'li_a0':3,'tail_JAL_x0_to_18FEE':lr[0],'existing_incoming':refs,'same_body_alias_feasible':True,'alias_already_present':False,'required_alias_contract':['GLOBAL','FUNC','HIDDEN','same_section','same_value','same_size6','identical_body'],'new_alias_does_not_prove_physical_or_portable_ABI':True}})
assert before=={str(p):sha(p) for p in inputs}
print(json.dumps({'schema':'R55-independent-delivered-service-link-baseline','passed':True,'compiled':False,'source_sha256':before,'unchanged':True,'product_identity':{'round':54,'members':305,'model_inputs':218,'manifest_sha256':sha(MANIFEST),'verification_sha256':sha(VERIFY),'all_members_size_and_hash_matched':True},'delivered_native_source_identity':sourceproof,'runs':runs,'scope_phase':'before_final_R55_plan_and_source_freeze','new_candidate_bodies_read':False,'only_existing_source_and_native_ELF_metadata_reviewed':True,'ROM_ABI_or_callback_binding_verified':False,'new_RAM_or_code_allocation':False,'opaque_contents_or_individual_hash_accessed':False,'original_executed':False,'target_executed':False,'emulated':False,'network':False,'hardware':False},separators=(',',':')))

