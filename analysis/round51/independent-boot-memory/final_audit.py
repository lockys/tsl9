"""R51 final readonly source/artifact/link audit with exact historical producer binding."""
import ast,hashlib,json,pathlib,re,struct
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');OLD=ROUND/'prior-product/export-manifest.json';BASE='a16c71a0e773366535de81cf0058dfff3a8b3d682c29e28b897942d6cc93bfc6';CURRENT='89cb782202a78cb13aee7a226ff0ddc9f4cf5aba0b9da6ce5fc0e61e87f79a50';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
assert sha(PRODUCT)==CURRENT and sha(OLD)==BASE;current=json.loads(PRODUCT.read_text('utf-8'));old=json.loads(OLD.read_text('utf-8'));assert current['round']==51 and len(current['files'])==290 and old['round']==50 and len(old['files'])==284
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
sources={};objects={};host_artifacts={};stack={};aliases=[];receipts={}
def sourcecheck(path,expected,receipt):
 original=pathlib.Path(path);effective=original
 if original==PRODUCT:
  phase=receipts[receipt]['product_baseline']
  if expected==BASE:assert phase=={'round':50,'files':284,'sha256':BASE};effective=OLD
  else:assert expected==CURRENT and phase=={'round':51,'files':290,'sha256':CURRENT}
  aliases.append({'receipt':receipt,'producer_phase':phase,'verified_at':str(effective),'producer_not_rewritten':True})
 if original==OWN/'audit_native.py' and receipt=='diagnostic-pre-harness-fix-unit-evidence.json':
  assert expected=='2f15826514c0ab934cc682b3840d289f17a0eb3a89be0c6d8b9462da9289bebc';effective=OWN/'diagnostic-native-red-preimage.py';aliases.append({'receipt':receipt,'historical_checker_sha256':expected,'verified_at':str(effective),'producer_not_rewritten':True})
 assert sha(effective)==expected,(receipt,str(original));sources.setdefault((str(effective),expected),{'path':str(effective),'sha256':expected,'receipts':[]})['receipts'].append(receipt)
def objectcheck(item):
 p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True};return o
for name in ('static-evidence.json','host-evidence.json','red-evidence.json','unit-evidence.json','platform-evidence.json','diagnostic-pre-harness-fix-unit-evidence.json'):
 receipt=json.loads((OWN/name).read_text('utf-8'));receipts[name]=receipt
 for path,expected in receipt['source_sha256'].items():sourcecheck(path,expected,name)
 for run in receipt.get('runs',[]):
  for item in run.get('objects',[])+[run[k] for k in ('raw_object','unit','platform') if isinstance(run.get(k),dict)]:objectcheck(item)
  for item in run.get('artifacts',[]):
   p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];host_artifacts[str(p)]=item
  for item in run.get('stack_usage',[]):assert sha(pathlib.Path(item['path']))==item['sha256'];stack[item['path']]=item['sha256']
snapshots=[]
for phase in ('red','green','platform','host-red','host-green'):
 d=json.loads((OWN/(phase+'-baseline-manifest.json')).read_text('utf-8'))
 for item in d['files']:assert sha(pathlib.Path(item['copy']))==sha(pathlib.Path(item['source']))==item['sha256']
 snapshots.append({'phase':phase,'files':len(d['files']),'source_and_copy_unchanged':True})
host=receipts['host-evidence.json'];assert host['passed'] and len(host['runs'])==4 and all(x['result']['checks']==434 for x in host['runs'])
for x in host['runs']:assert x['actual_exit']==(1 if x['phase']=='host-red' else 0) and x['result']['failures']==(188 if x['phase']=='host-red' else 0)
red=receipts['red-evidence.json'];unit=receipts['unit-evidence.json'];platform=receipts['platform-evidence.json'];assert red['actual_exit']==1 and red['failed_body_checks']==2 and not red['passed'] and unit['actual_exit']==0 and unit['passed'] and platform['passed']
for run in red['runs']:assert run['review']['negative_object_identical_to_sealed_R50_unit'] and run['review']['failure_count']==1 and run['review']['body_checks'][1]['passed']
main=[]
for kind,receipt,stem in [('unit',unit,'stage-target-bridge-frame-native-'),('platform',platform,'stage-image-platform-native-')]:
 for run in receipt['runs']:
  p=ROUND/(stem+run['language']+'.json');stage=json.loads(p.read_text('utf-8'));item=run[kind];assert stage['passed'] and stage['object_sha256']==item['sha256'] and stage['object_bytes']==item['bytes'];o=objectcheck(item);sp=pathlib.Path(stage['object']);assert sha(sp)==item['sha256'];objectcheck(item|{'path':str(sp)})
  main.append({'kind':kind,'language':run['language'],'receipt_path':str(p),'receipt_sha256':sha(p),'main_and_independent_object_identical':True,'object_sha256':item['sha256']})
  if kind=='unit':assert len(run['review']['call_proofs'])==1 and len(run['review']['PC_pair_proofs'])==2 and {p['target'] for p in run['review']['PC_pair_proofs']}=={'__tsl9_config_records','__tsl9_ble_state'} and len(o['undefined'])==2 and len(o['relocations'])==5
  else:
   assert len(o['exports'])==56 and len(o['undefined'])==54 and len(o['relocations'])==615 and len(run['prior_R50_physical_function_bodies_preserved'])==229 and len(run['prior_R50_hidden_alias_bodies_preserved'])==15 and len(run['prior_twenty_raw_objects_unchanged'])==20 and run['readonly_total_bytes']==353 and len(run['vector_review']['slot_records'])==62 and run['reset_MEPC_entry_proof']['symbolically_resolves_to_18B_entry'];assert run['relocation_preservation']['identical']==614 and len(run['relocation_preservation']['only_change'])==1 and run['no_new_allocated_nonexecutable_or_writable_data'];assert not sym(o,'__tsl9_settings_default_1a334')['section'] and not any(s['name']=='__tsl9_bridge_slots_c790' for s in o['symbols'])
freeze=[]
for name,keys in [('native-freeze-unit.json',('host_source_sha256','native_source_sha256')),('native-freeze-platform.json',('source_sha256',))]:
 p=ROUND/name;d=json.loads(p.read_text('utf-8'));n=0
 for key in keys:
  for path,expected in d[key].items():assert sha(pathlib.Path(path))==expected;n+=1
 freeze.append({'path':str(p),'sha256':sha(p),'fixed_files':n,'all_unchanged':True})
links=[]
for name in ('README.md','verification.md'):
 p=OWN/name
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
  assert not re.match(r'\w+://',target);q=(p.parent/target.split('#')[0]).resolve();assert q.is_relative_to(OWN) and (q.exists() or q==OWN/'final-audit.json');links.append({'document':name,'target':target,'exists_or_this_receipt':True})
capture=OWN/'native-output/platform-run.json';assert json.loads(capture.read_text('utf-8'))==platform;capture_record={'path':str(capture),'sha256':sha(capture),'bytes':capture.stat().st_size,'complete_JSON_equal_to_retained_receipt':True};package=[]
for p in sorted(OWN.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(OWN)
 if any(x.startswith('native-') for x in rel.parts) or p.name=='final-audit.json':continue
 package.append({'path':rel.as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
members=[]
for item in current['files']:
 p=(PRODUCT.parent/item['file']).resolve();assert p.is_relative_to(PRODUCT.parent) and p.stat().st_size==item['bytes'] and sha(p)==item['sha256'];members.append([item['file'],item['bytes'],item['sha256']])
assert len(members)==290 and sha(PRODUCT)==CURRENT and sha(OLD)==BASE
print(json.dumps({'schema':'R51-independent-BOOT-input-artifact-link-final-audit','passed':True,'phase':'completed-product-copy / analysis-pending','product_phase_policy':'R50 producers284 retained at exact prior-product; actual later R51 platform290 retained as currentproducer; no relabeling','historical_product_phase':{'round':50,'files':284,'sha256':BASE,'verified_at':str(OLD)},'current_product_phase':{'round':51,'files':290,'sha256':CURRENT,'verified_at':str(PRODUCT)},'current_product_member_hashes':{'files':290,'all_size_and_sha256_matched':True,'manifest_member_records_sha256':hashlib.sha256(json.dumps(members,separators=(',',':')).encode()).hexdigest()},'historical_input_aliases':aliases,'source_checks':list(sources.values()),'snapshot_checks':snapshots,'object_checks':list(objects.values()),'host_artifact_hash_checks':list(host_artifacts.values()),'stack_usage_hash_checks':[{'path':p,'sha256':h} for p,h in stack.items()],'source_freeze_checks':freeze,'main_receipt_agreement':main,'full_native_stdout_capture':capture_record,'markdown_links':links,'package_files_excluding_generated_native_and_this_receipt':package,'package_file_count':len(package),'source_sha256':{str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(HELPER):sha(HELPER)},'initialized_data_or_original_callback_lookup_contents_read':False,'opaque_constant_contents_or_individual_hash':False,'host_checker_executed':True,'original_executed':False,'target_executed':False,'emulated':False,'network':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
