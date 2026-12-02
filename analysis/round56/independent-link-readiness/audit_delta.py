"""R56 staged118-UND delta; inspect existing ELF only, no compilation or original artifact reads."""
import ast,hashlib,json,pathlib,struct,collections
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];ROUND=OWN.parent;FH=ROOT/'apk-analysis/tsl9-function-hardware';BASE=OWN/'inventory-120.json';R55=FH/'fifty-fifth-round/independent-service-events-link';OLD=R55/'platform-evidence.json';H=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';VIS=FH/'forty-first-round/independent-rtc-startup/audit_alias.py';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');MANIFEST=PRODUCT/'export-manifest.json';SPECS=ROUND/'native-specs.json';NEW={'tsl9_runtime_unported_13156','tsl9_runtime_unported_13cc8'};ALIAS='tsl9_internal_ble_frame_8cfa'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads(BASE.read_text('utf-8'));assert sha(BASE)=='5f41a0e882c42cf975c22257579fed63b9b15f65d1fb37e66d3b85309cf90ea5';assert sha(OLD)==base['source_sha256'][str(OLD)]
old=json.loads(OLD.read_text('utf-8'));assert sha(H)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(H)] and sha(VIS)==old['source_sha256'][str(VIS)]
for p,names in [(H,('cstr','elf','sym','body')),(VIS,('visibility',))]:
 ds=[x for x in ast.parse(p.read_text('utf-8')).body if isinstance(x,ast.FunctionDef) and x.name in names];exec(compile(ast.Module(body=ds,type_ignores=[]),str(p),'exec'),globals())
inputs=[BASE,OLD,H,PIN,VIS,MANIFEST,SPECS,ROUND/'platform-c.json',ROUND/'platform-cpp.json',pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs};assert sha(MANIFEST)=='1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5'
specs=json.loads(SPECS.read_text('utf-8'));assert len(specs)==4;runs=[];artifacts=[]
def artifact(p,expected):
 p=pathlib.Path(p).resolve();assert p.is_relative_to(ROOT) and not p.is_relative_to(PRODUCT) and sha(p)==expected;o=elf(p);artifacts.append({'path':str(p),'sha256':expected,'bytes':p.stat().st_size});return o
def records(o):
 return {(o['sections'][r['section']]['name'],r['offset'],r['type']):(r['symbol'],o['sections'][r['symbol_section']]['name'] if r['defined'] else '',r['symbol_value'],r['addend'],r['defined']) for r in o['relocations']}
for lang in ('c','cpp'):
 stage=json.loads((ROUND/('platform-'+lang+'.json')).read_text('utf-8'));assert stage['passed'] and len(stage['components'])==26
 o=artifact(stage['object'],stage['object_sha256']);prior=next(x for x in old['runs'] if x['language']==lang);previous=artifact(prior['platform']['path'],prior['platform']['sha256']);assert set(o['undefined'])==set(previous['undefined'])-NEW and len(o['undefined'])==118 and len(o['relocations'])==886
 same=[];changed=[]
 for item,prev in zip(stage['components'][:25],prior['objects']):
  raw=artifact(item['object'],item['object_sha256']);name=pathlib.Path(prev['path']).stem
  if name=='target_bridge_frame':assert raw['sha256']!=prev['sha256'];changed.append(name)
  else:assert raw['sha256']==prev['sha256'];same.append(name)
 assert len(same)==24 and changed==['target_bridge_frame'];artifact(stage['components'][25]['object'],stage['components'][25]['object_sha256'])
 oldfunc=[s for s in previous['symbols'] if s['type']==2 and s['size']];assert len(oldfunc)==280
 for s in oldfunc:
  t=sym(o,s['name']);assert t['type']==2 and t['size']==s['size'] and body(o,t['name'])==body(previous,s['name']) and visibility(o,t['name'])==visibility(previous,s['name'])
 aliases=[s for s in oldfunc if s['bind']==1 and visibility(previous,s['name'])==2];assert len(aliases)==26
 a=sym(o,ALIAS);t=sym(o,'tsl9_ble_frame_8cfa');assert a['bind']==1 and a['type']==2 and visibility(o,ALIAS)==2 and a['section']==t['section'] and a['value']==t['value'] and a['size']==t['size']==280 and body(o,ALIAS)==body(o,t['name'])
 funcs=[s for s in o['symbols'] if s['type']==2 and s['size']];assert len(funcs)==285 and len({(s['section'],s['value'],s['size']) for s in funcs})==258
 assert set(o['exports'])==set(previous['exports'])|NEW|{ALIAS} and len(o['exports'])==82 and sum(visibility(o,n)==2 for n in o['exports'])==27
 ro=[s for s in previous['symbols'] if s['type']==1 and s['size']];nr=[s for s in o['symbols'] if s['type']==1 and s['size']];assert {(s['name'],s['size']) for s in ro}=={(s['name'],s['size']) for s in nr} and sum(s['size'] for s in nr)==441 and all(body(o,s['name'])==body(previous,s['name']) for s in ro)
 rr,nn=records(previous),records(o);assert len(rr)==878 and len(nn)==886 and set(rr)<=set(nn);bind=[]
 for key,value in rr.items():
  current=nn[key]
  if value==current:continue
  assert key[2]==23 and value[0]==current[0] and value[0] in NEW and not value[4] and current[4] and value[3]==current[3]==0;target=sym(o,value[0]);assert target['type']==2 and current[1]==o['sections'][target['section']]['name'] and current[2]==target['value'];bind.append({'site':key,'old':value,'new':current,'exact_new_FUNC':True})
 assert len(bind)==2 and len(set(nn)-set(rr))==8
 incoming=[]
 for r in previous['relocations']:
  if r['symbol'] not in NEW or r['defined']:continue
  owners=[s for s in oldfunc if s['section']==r['section'] and s['value']<=r['offset']<s['value']+s['size']];assert len(owners)==1;owner=owners[0];offset=r['offset']-owner['value'];now=sym(o,owner['name']);hr=next(x for x in o['relocations'] if x['section']==now['section'] and x['offset']==now['value']+offset);lo=next(x for x in o['relocations'] if x['section']==now['section'] and x['offset']==now['value']+offset+4);assert hr['type']==23 and hr['defined'] and lo['type'] in (24,25) and lo['defined'] and lo['symbol_section']==now['section'] and lo['symbol_value']+lo['addend']==now['value']+offset;incoming.append({'caller':owner['name'],'offset':offset,'target':r['symbol'],'HI':hr,'LO':lo,'own_HI_anchor_preserved':True})
 checks=[]
 for spec in specs:
  s=sym(o,spec['name']);assert s['type']==2 and s['size']==spec['bytes'];code=body(o,s['name'])
  for c in spec['calls']:
   r=next(x for x in o['relocations'] if x['section']==s['section'] and x['offset']==s['value']+c['offset']);target=sym(o,c['name']);assert r['type']==17 and r['defined'] and r['symbol_section']==target['section'] and r['symbol_value']+r['addend']==target['value'] and int.from_bytes(code[c['offset']:c['offset']+4],'little')&4095==0x6f|(c['rd']<<7)
  for p in spec['pairs']:
   h=next(x for x in o['relocations'] if x['section']==s['section'] and x['offset']==s['value']+p['offset']);l=next(x for x in o['relocations'] if x['section']==s['section'] and x['offset']==s['value']+p['lo_offset']);assert h['type']==23 and h['symbol']==p['symbol'] and not h['defined'] and h['addend']==p['addend'] and l['type']==p['lo_type'] and l['defined'] and l['symbol_section']==s['section'] and l['symbol_value']+l['addend']==s['value']+p['offset']
  checks.append({'name':s['name'],'bytes':s['size'],'calls':len(spec['calls']),'pairs':len(spec['pairs']),'actual_binding_schema_passed':True,'new_original_body_read':False})
 runs.append({'language':lang,'platform_path':o['path'],'platform_sha256':o['sha256'],'bytes':o['bytes'],'components':26,'public':55,'hidden':27,'undefined':118,'relocations':886,'readonly_bytes':441,'distinct_function_bodies':258,'FUNC_names':285,'old_254_distinct_bodies_and_280_names_preserved':True,'old_26_aliases_preserved':True,'old_24_raw_components_preserved':same,'changed_alias_container':changed,'new_alias':{'name':ALIAS,'body':t['name'],'bytes':280,'strong_hidden_same_body':True},'old_878_relocation_delta':{'unchanged':876,'changed_HI':bind,'new_records':8},'incoming_closed_callbacks':incoming,'new_authored_ELF_schema_checks':checks,'old_RO_vector_IRQ_MEPC_and_44_table_relocs_preserved':True,'new_original_code_or_data_read':False})
assert before=={str(p):sha(p) for p in inputs} and all(sha(pathlib.Path(x['path']))==x['sha256'] for x in artifacts)
remaining=[e['symbol'] for e in base['entries'] if e['symbol'] not in NEW];counts=dict(collections.Counter(e['category'] for e in base['entries'] if e['symbol'] not in NEW));assert len(remaining)==118
print(json.dumps({'schema':'R56-readonly-staged-118-delta','passed':True,'source_sha256':before,'unchanged':True,'original_120_inventory_sha256':sha(BASE),'removed_UND':sorted(NEW),'introduced_UND':[],'remaining_UND':remaining,'remaining_counts':counts,'runs':runs,'artifact_identity':artifacts,'product_phase_at_review':'R55 live310/221; R56 staged ELF only, before product copy','product_manifest_sha256':sha(MANIFEST),'destination_build_accessed':False,'new_original_body_or_data_read':False,'compiled':False,'native_producer_rerun':False,'original_executed':False,'target_executed':False,'emulated':False,'network':False,'hardware':False,'final_link_or_BIN_ready':False},separators=(',',':')))

