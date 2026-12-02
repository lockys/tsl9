"""R41 final read-only audit, two explicitly known product phases; no target execution."""
import ast,hashlib,json,pathlib,re,struct
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';BASELINE='a1d57d91ec8772141c70d4cb030bbf7694fa7ac01437a9e024fb4ae296cb62e4';OLD_ORACLE='69378d1de9a43d4d2a3d856505057fa6edf2087c1662991b0019c0853c2d477a'
OLD=ROUND/'prior-product/export-manifest.json';CURRENT='c7b422430d22f48e28fbd3495665f398195d23fbaebbbb5ec3efc228d24173d8'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(PRODUCT)==CURRENT and sha(OLD)==BASELINE;product=json.loads(PRODUCT.read_text('utf-8'));historical=json.loads(OLD.read_text('utf-8'));assert product['round']==41 and len(product['files'])==239 and historical['round']==40 and len(historical['files'])==234;assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)]
defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals());source_checks={};oracle_aliases=[];objects={};stack={}
for name in ('static-evidence.json','stub-red.json','green-initial-check.json','unit-evidence.json','alias-red.json','alias-green.json','platform-evidence.json'):
 receipt=json.loads((OWN/name).read_text('utf-8'))
 for raw_path,expected in receipt['source_sha256'].items():
  p=pathlib.Path(raw_path);effective=p
  if p==OWN/'audit_native.py' and expected==OLD_ORACLE:
   assert name in ('stub-red.json','green-initial-check.json');effective=OWN/'oracle-initial/audit_native.py';oracle_aliases.append({'receipt':name,'actual_historical_source':str(p),'verified_archived_exact_source':str(effective),'sha256':expected})
  if p==PRODUCT:assert receipt['product_baseline']=={'round':40,'files':234,'sha256':BASELINE};effective=OLD
  assert sha(effective)==expected,(name,str(p));key=(str(effective),expected);source_checks.setdefault(key,{'path':str(effective),'sha256':expected,'receipts':[]})['receipts'].append(name)
 for run in receipt.get('runs',[]):
  for item in run.get('objects',[])+[run[k] for k in ('raw_object','unit','platform','old_object','object') if isinstance(run.get(k),dict)]:
   p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True}
  for item in run.get('stack_usage',[]):assert sha(pathlib.Path(item['path']))==item['sha256'];stack[item['path']]=item['sha256']
snapshots=[]
for phase in ('red','green','alias','platform'):
 m=json.loads((OWN/(phase+'-baseline-manifest.json')).read_text('utf-8'))
 for x in m['files']:assert sha(pathlib.Path(x['copy']))==x['sha256'] and sha(pathlib.Path(x['source']))==x['sha256']
 snapshots.append({'phase':phase,'files':len(m['files']),'source_and_copy_unchanged':True})
links=[]
for name in ('README.md','verification.md','oracle-correction.md','platform-output-recovery.md'):
 p=OWN/name
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
  assert not re.match(r'\w+://',target);q=(p.parent/target.split('#')[0]).resolve();assert q.exists() and q.is_relative_to(OWN);links.append({'document':name,'target':target,'exists':True})
platform=json.loads((OWN/'platform-evidence.json').read_text('utf-8'));unit=json.loads((OWN/'unit-evidence.json').read_text('utf-8'));stage_checks=[]
for kind,receipt,stem in [('platform',platform,'stage-image-platform-native-'),('unit',unit,'stage-target-ble-services-native-')]:
 for run in receipt['runs']:
  stage_path=ROUND/(stem+run['language']+'.json');stage=json.loads(stage_path.read_text('utf-8'));item=run[kind];assert stage['passed'] and stage['object_sha256']==item['sha256'] and stage['object_bytes']==item['bytes'];p=pathlib.Path(stage['object']);assert sha(p)==item['sha256'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['undefined']==item['undefined'] and o['exports']==item['exports'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True};stage_checks.append({'kind':kind,'language':run['language'],'receipt_path':str(stage_path),'receipt_sha256':sha(stage_path),'main_and_independent_object_identical':True,'object_sha256':item['sha256']})
  if kind=='platform':assert len(run['prior_R40_functions_preserved'])==114 and len(run['prior_nine_raw_objects_unchanged'])==9 and len(run['two_raw_objects_changed_for_actual_alias'])==2 and len(run['vector_review']['slot_records'])==62 and run['reset_MEPC_entry_proof']['symbolically_resolves_to_18B_entry'] and len(run['five_shared_call_references'])==5
package=[]
for p in sorted(OWN.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(OWN)
 if any(x.startswith('native-') for x in rel.parts) or p.name=='final-audit.json':continue
 package.append({'path':rel.as_posix(),'sha256':sha(p),'bytes':p.stat().st_size})
assert sha(PRODUCT)==CURRENT and sha(OLD)==BASELINE
print(json.dumps({'schema':'R41-independent-final-input-artifact-link-audit','passed':True,'seal_phase':'post-product-copy-two-known-phases','producer_product_phase':{'round':40,'files':234,'sha256':BASELINE,'verified_at':str(OLD),'native_producers_preserved':True},'current_product_phase':{'round':41,'files':239,'sha256':CURRENT,'verified_at':str(PRODUCT)},'historical_oracle_source_aliases':oracle_aliases,'source_checks':list(source_checks.values()),'snapshot_checks':snapshots,'object_checks':list(objects.values()),'stack_usage_hash_checks':[{'path':p,'sha256':h} for p,h in stack.items()],'markdown_links':links,'main_receipt_agreement':stage_checks,'package_files_excluding_generated_native_and_this_receipt':package,'package_file_count':len(package),'source_sha256':{str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(HELPER):sha(HELPER)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'final_image':False},separators=(',',':')))
