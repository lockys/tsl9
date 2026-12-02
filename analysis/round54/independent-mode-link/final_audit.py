"""R54 final readonly source/artifact/link audit with exact historical producer binding."""
import ast,hashlib,json,pathlib,re,struct,sys
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');OLD=ROUND/'prior-product/export-manifest.json';BASE='41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac';CURRENT=sys.argv[1];HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
assert sha(PRODUCT)==CURRENT and sha(OLD)==BASE;current=json.loads(PRODUCT.read_text('utf-8'));old=json.loads(OLD.read_text('utf-8'));assert current['round']==54 and len(current['files'])==305 and old['round']==53 and len(old['files'])==300
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
sources={};objects={};host_artifacts={};stack={};aliases=[];receipts={}
def sourcecheck(path,expected,receipt):
 original=pathlib.Path(path);effective=original
 if original==PRODUCT:
  phase=receipts[receipt]['product_baseline']
  if expected==BASE:assert phase=={'round':53,'files':300,'sha256':BASE};effective=OLD
  else:assert expected==CURRENT and phase=={'round':54,'files':305,'sha256':CURRENT}
  aliases.append({'receipt':receipt,'producer_phase':phase,'verified_at':str(effective),'producer_not_rewritten':True})

 assert sha(effective)==expected,(receipt,str(original));sources.setdefault((str(effective),expected),{'path':str(effective),'sha256':expected,'receipts':[]})['receipts'].append(receipt)
def objectcheck(item):
 p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True};return o
for name in ('static-evidence.json','red-evidence.json','unit-evidence.json','platform-evidence.json'):
 receipt=json.loads((OWN/name).read_text('utf-8'));receipts[name]=receipt
 for path,expected in receipt['source_sha256'].items():sourcecheck(path,expected,name)
 for run in receipt.get('runs',[]):
  for item in run.get('objects',[])+[run[k] for k in ('raw_object','unit','platform') if isinstance(run.get(k),dict)]+[probe[k] for probe in run.get('alias_probe_RED_GREEN',[]) for k in ('raw_object','object')]:objectcheck(item)
  for item in run.get('artifacts',[]):
   p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];host_artifacts[str(p)]=item
  for item in run.get('stack_usage',[]):assert sha(pathlib.Path(item['path']))==item['sha256'];stack[item['path']]=item['sha256']
snapshots=[]
for phase in ('red','green','platform'):
 d=json.loads((OWN/(phase+'-baseline-manifest.json')).read_text('utf-8'))
 for item in d['files']:assert sha(pathlib.Path(item['copy']))==sha(pathlib.Path(item['source']))==item['sha256']
 snapshots.append({'phase':phase,'files':len(d['files']),'source_and_copy_unchanged':True})
red=receipts['red-evidence.json'];unit=receipts['unit-evidence.json'];platform=receipts['platform-evidence.json'];assert red['actual_exit']==1 and red['failure_count']==30 and not red['passed'] and unit['actual_exit']==0 and unit['passed'] and platform['passed']
for run in red['runs']:assert run['review']['failure_count']==8 and run['table_review']['failure_count']==7 and all(not x['passed'] for x in run['review']['body_checks'])
main=[]
for kind,receipt,stem in [('unit',unit,'native-green-'),('platform',platform,'platform-stage-')]:
 for run in receipt['runs']:
  p=ROUND/(stem+run['language']+'.json');stage=json.loads(p.read_text('utf-8'));item=run[kind];assert stage['passed'] and stage['object_sha256']==item['sha256'] and stage['object_bytes']==item['bytes'];o=objectcheck(item);sp=pathlib.Path(stage['object']);assert sha(sp)==item['sha256'];objectcheck(item|{'path':str(sp)})
  main.append({'kind':kind,'language':run['language'],'receipt_path':str(p),'receipt_sha256':sha(p),'main_and_independent_object_identical':True,'object_sha256':item['sha256']})
  if kind=='unit':assert len(run['review']['call_proofs'])==30 and len(run['review']['PC_pair_proofs'])==9 and len(o['exports'])==3 and len(o['undefined'])==18 and len(o['relocations'])==62 and sum(p['kind']=='S' for p in run['review']['PC_pair_proofs'])==2 and all(p['verified'] for p in run['review']['PC_pair_proofs'])
  else:
   assert len(o['exports'])==76 and len(o['undefined'])==119 and len(o['relocations'])==822 and len(run['prior_R53_physical_function_bodies_preserved'])==239 and len(run['prior_R53_hidden_alias_bodies_preserved'])==17 and len(run['prior_nineteen_raw_objects_unchanged'])==19 and run['readonly_total_bytes']==441 and len(run['vector_review']['slot_records'])==62 and run['reset_MEPC_entry_proof']['symbolically_resolves_to_18B_entry'];assert len(run['new_shared_alias_bindings'])==8 and [x['actual_exit'] for x in run['alias_probe_RED_GREEN']]==[1,0]*4 and run['old_dispatch_table_ADD_SUB_relocations_preserved']==30 and run['new_readonly_28B_table_only_no_writable_data'];assert not sym(o,'__tsl9_settings_default_1a334')['section'];assert run['mode_table_review']['failure_count']==0 and len(run['mode_table_review']['entry_proofs'])==7
  assert not sym(o,'tsl9_mode_reference_104ae')['section'] and not sym(o,'tsl9_mode_reference_199fc')['section']
  if kind=='unit':assert run['table_review']['failure_count']==0 and len(run['table_negative_probes'])==18

freeze=[]
for name,keys in [('native-green-c.json',('source_sha256',)),('platform-stage-c.json',('source_sha256',))]:
 p=ROUND/name;d=json.loads(p.read_text('utf-8'));n=0
 for key in keys:
  for path,expected in d[key].items():assert sha(pathlib.Path(path))==expected;n+=1
 freeze.append({'path':str(p),'sha256':sha(p),'fixed_files':n,'all_unchanged':True})
destination_path=ROUND/'destination-verification.json';destination_sha=sha(destination_path);destination=json.loads(destination_path.read_text('utf-8'));assert destination['passed'] and destination['product_manifest_sha256']==CURRENT and destination['compiled_body_checks']==488 and len(destination['results'])==5;destination_runs=[]
for result in destination['results']:
 assert result['exit_code']==0 and result['receipt']['passed'];item=result['receipt']
 if result['key']=='integrity':assert item['checked']==305;destination_runs.append({'key':result['key'],'actual_exit':0,'members':305});continue
 language='cpp' if result['key'].endswith('-cpp') else 'c';kind='unit' if result['key'].startswith('target-mode-setup') else 'platform';receipt=unit if kind=='unit' else platform;expected=next(r[kind] for r in receipt['runs'] if r['language']==language);assert item['object_sha256']==expected['sha256'] and item['object_bytes']==expected['bytes'];objectcheck(expected|{'path':item['object']});destination_runs.append({'key':result['key'],'actual_exit':0,'object_sha256':item['object_sha256'],'object_bytes':item['object_bytes'],'independent_stage_and_destination_identical':True})
assert sha(destination_path)==destination_sha;destination_proof={'path':str(destination_path),'sha256':destination_sha,'actual_exit0_runs':destination_runs,'compiled_body_checks':488,'root_verification_local_still_prior_R53':True}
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
assert len(members)==305 and sha(PRODUCT)==CURRENT and sha(OLD)==BASE
print(json.dumps({'schema':'R54-independent-control-link-final-audit','passed':True,'phase':'completed-product-copy / analysis-pending','product_phase_policy':'Original R53 producers300 retained at exact prior-product; actual currentR54 product305 checked independently; no relabeling','historical_product_phase':{'round':53,'files':300,'sha256':BASE,'verified_at':str(OLD)},'current_product_phase':{'round':54,'files':305,'sha256':CURRENT,'verified_at':str(PRODUCT)},'current_product_member_hashes':{'files':305,'all_size_and_sha256_matched':True,'manifest_member_records_sha256':hashlib.sha256(json.dumps(members,separators=(',',':')).encode()).hexdigest()},'historical_input_aliases':aliases,'source_checks':list(sources.values()),'snapshot_checks':snapshots,'object_checks':list(objects.values()),'host_artifact_hash_checks':list(host_artifacts.values()),'stack_usage_hash_checks':[{'path':p,'sha256':h} for p,h in stack.items()],'source_freeze_checks':freeze,'destination_verification':destination_proof,'main_receipt_agreement':main,'full_native_stdout_capture':capture_record,'markdown_links':links,'package_files_excluding_generated_native_and_this_receipt':package,'package_file_count':len(package),'source_sha256':{str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(HELPER):sha(HELPER)},'initialized_data_or_other_original_callback_lookup_contents_read':False,'only_admitted_new_original_table_content_range':'1A318..1A334','opaque_constant_contents_or_individual_hash':False,'all_62_new_relocation_contracts_checked':True,'host_checker_executed':True,'original_executed':False,'target_executed':False,'emulated':False,'network':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
