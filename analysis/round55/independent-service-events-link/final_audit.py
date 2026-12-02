"""R55 final readonly source/artifact/link audit with exact historical producer binding."""
import ast,hashlib,json,pathlib,re,struct,sys
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');OLD=ROUND/'prior-product/export-manifest.json';BASE='bd9038573c95426030f8ad3f42d9053986979c09507c3c841660a9dc10a6a772';CURRENT=sys.argv[1];HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
assert sha(PRODUCT)==CURRENT and sha(OLD)==BASE;current=json.loads(PRODUCT.read_text('utf-8'));old=json.loads(OLD.read_text('utf-8'));assert current['round']==55 and len(current['files'])==310 and old['round']==54 and len(old['files'])==305
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
sources={};objects={};host_artifacts={};stack={};aliases=[];receipts={}
def sourcecheck(path,expected,receipt):
 original=pathlib.Path(path);effective=original
 if original==PRODUCT:
  phase=receipts[receipt].get('product_baseline') or {'round':receipts[receipt]['product_identity']['round'],'files':receipts[receipt]['product_identity']['members'],'sha256':receipts[receipt]['product_identity']['manifest_sha256']}
  if expected==BASE:assert phase=={'round':54,'files':305,'sha256':BASE};effective=OLD
  else:assert expected==CURRENT and phase=={'round':55,'files':310,'sha256':CURRENT}
  aliases.append({'receipt':receipt,'producer_phase':phase,'verified_at':str(effective),'producer_not_rewritten':True})

 assert sha(effective)==expected,(receipt,str(original));sources.setdefault((str(effective),expected),{'path':str(effective),'sha256':expected,'receipts':[]})['receipts'].append(receipt)
def objectcheck(item):
 p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True};return o
for name in ('baseline-evidence.json','static-evidence.json','red-evidence.json','unit-evidence.json','alias-evidence.json','platform-evidence.json'):
 receipt=json.loads((OWN/name).read_text('utf-8'));receipts[name]=receipt
 for path,expected in receipt['source_sha256'].items():sourcecheck(path,expected,name)
 if name=='baseline-evidence.json':continue
 for run in receipt.get('runs',[]):
  for item in run.get('objects',[])+[run[k] for k in ('raw_object','unit','platform') if isinstance(run.get(k),dict)]+[probe[k] for probe in run.get('alias_probe_RED_GREEN',[]) for k in ('raw_object','object')]:objectcheck(item)
  for item in run.get('artifacts',[]):
   p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];host_artifacts[str(p)]=item
  for item in run.get('stack_usage',[]):assert sha(pathlib.Path(item['path']))==item['sha256'];stack[item['path']]=item['sha256']
snapshots=[]
for phase in ('red','green','alias-red','alias-green','platform'):
 d=json.loads((OWN/(phase+'-baseline-manifest.json')).read_text('utf-8'))
 for item in d['files']:assert sha(pathlib.Path(item['copy']))==sha(pathlib.Path(item['source']))==item['sha256']
 snapshots.append({'phase':phase,'files':len(d['files']),'source_and_copy_unchanged':True})
red=receipts['red-evidence.json'];unit=receipts['unit-evidence.json'];platform=receipts['platform-evidence.json'];assert red['actual_exit']==1 and red['failed_body_checks']==14 and not red['passed'] and unit['actual_exit']==0 and unit['passed'] and platform['passed']
for run in red['runs']:assert run['review']['failure_count']==7 and all(not x['passed'] for x in run['review']['body_checks'])
main=[]
for kind,receipt,stem in [('unit',unit,'native-green-'),('platform',platform,'platform-stage-')]:
 for run in receipt['runs']:
  p=ROUND/(stem+run['language']+'.json');stage=json.loads(p.read_text('utf-8'));item=run[kind];assert stage['passed'] and stage['object_sha256']==item['sha256'] and stage['object_bytes']==item['bytes'];o=objectcheck(item);sp=pathlib.Path(stage['object']);assert sha(sp)==item['sha256'];objectcheck(item|{'path':str(sp)})
  main.append({'kind':kind,'language':run['language'],'receipt_path':str(p),'receipt_sha256':sha(p),'main_and_independent_object_identical':True,'object_sha256':item['sha256']})
  if kind=='unit':assert len(run['review']['call_proofs'])==12 and len(run['review']['PC_pair_proofs'])==22 and len(o['exports'])==2 and len(o['undefined'])==9 and len(o['relocations'])==56 and sum(p['kind']=='S' for p in run['review']['PC_pair_proofs'])==7 and all(p['verified'] for p in run['review']['PC_pair_proofs'])
  else:
   assert len(o['exports'])==79 and len(o['undefined'])==120 and len(o['relocations'])==878 and len(run['prior_R54_physical_function_bodies_preserved'])==247 and len(run['prior_R54_hidden_alias_bodies_preserved'])==25 and len(run['prior_twenty_three_raw_objects_unchanged'])==23 and run['readonly_total_bytes']==441 and len(run['vector_review']['slot_records'])==62 and run['reset_MEPC_entry_proof']['symbolically_resolves_to_18B_entry'];assert run['RTC1950C_alias_binding']['bytes']==6 and run['old_table_ADD_SUB_relocations_preserved']==44 and run['no_new_allocated_nonexecutable_or_writable_data'] and len(run['incoming_root_bindings'])==2;assert not sym(o,'__tsl9_settings_default_1a334')['section']
  assert not sym(o,'tsl9_runtime_unported_15378')['section'] and not sym(o,'tsl9_runtime_unported_13156')['section'] and not sym(o,'tsl9_runtime_unported_13cc8')['section']
  if kind=='unit':assert len(run['limited_host_negative_probes'])==7 and all(p['rejected'] for p in run['limited_host_negative_probes'])
alias_receipt=receipts['alias-evidence.json'];assert alias_receipt['passed'] and [r['actual_exit'] for r in alias_receipt['runs']]==[1,0,1,0]
for run in alias_receipt['runs']:
 assert len(run['review']['old_function_names_preserved'])==15 and run['review']['old_code_bytes']==1930 and run['review']['old_relocations_preserved']==39
 phase='red' if run['phase']=='alias-red' else 'green';p=ROUND/('alias-'+phase+'-'+run['language']+'.json');stage=json.loads(p.read_text('utf-8'));assert stage['passed']==(phase=='green') and stage['object_sha256']==run['unit']['sha256'] and stage['object_bytes']==run['unit']['bytes'];objectcheck(run['unit']|{'path':stage['object']});main.append({'kind':run['phase'],'language':run['language'],'receipt_path':str(p),'receipt_sha256':sha(p),'main_and_independent_object_identical':True,'actual_independent_exit':run['actual_exit']})
baseline=receipts['baseline-evidence.json'];historical=[]
for item in baseline['delivered_native_source_identity']:
 assert sha(pathlib.Path(item['R54_source']))==sha(pathlib.Path(item['snapshot']))==item['sha256'];delivered=pathlib.Path(item['delivered']);effective=delivered
 if sha(delivered)!=item['sha256']:
  rel=delivered.relative_to(PRODUCT.parent);assert rel.as_posix() in ('experiments/tsl9-contract-model/src/target_ble_services.c','experiments/tsl9-contract-model/verify-image-platform-native.ps1');effective=ROUND/'prior-product'/rel;assert sha(effective)==item['sha256'];historical.append({'historical_delivered':str(delivered),'verified_at_prior_backup':str(effective),'sha256':item['sha256'],'producer_not_rewritten':True})
assert len(historical)==2
for run in baseline['runs']:
 for item in run['raw_components']+[run['platform']]:
  p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];o=elf(p);objects[str(p)]={'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p),'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':not o['writable_allocated']}
assert (OWN/'diagnostic-alias-import.py').read_text('utf-8').replace('import ast,hashlib','import ast,collections,hashlib').rstrip()==(OWN/'audit_alias.py').read_text('utf-8').rstrip()

freeze=[]
for name,keys in [('native-green-c.json',('source_sha256',)),('platform-stage-c.json',('source_sha256',))]:
 p=ROUND/name;d=json.loads(p.read_text('utf-8'));n=0
 for key in keys:
  for path,expected in d[key].items():assert sha(pathlib.Path(path))==expected;n+=1
 freeze.append({'path':str(p),'sha256':sha(p),'fixed_files':n,'all_unchanged':True})
destination_path=ROUND/'destination-verification.json';destination_sha=sha(destination_path);destination=json.loads(destination_path.read_text('utf-8'));assert destination['passed'] and destination['product_manifest_sha256']==CURRENT and destination['compiled_body_checks']==500 and len(destination['results'])==5;destination_runs=[]
for result in destination['results']:
 assert result['exit_code']==0 and result['receipt']['passed'];item=result['receipt']
 if result['key']=='integrity':assert item['checked']==310;destination_runs.append({'key':result['key'],'actual_exit':0,'members':310});continue
 language='cpp' if result['key'].endswith('-cpp') else 'c';kind='unit' if result['key'].startswith('target-ble-service-events') else 'platform';receipt=unit if kind=='unit' else platform;expected=next(r[kind] for r in receipt['runs'] if r['language']==language);assert item['object_sha256']==expected['sha256'] and item['object_bytes']==expected['bytes'];objectcheck(expected|{'path':item['object']});destination_runs.append({'key':result['key'],'actual_exit':0,'object_sha256':item['object_sha256'],'object_bytes':item['object_bytes'],'independent_stage_and_destination_identical':True})
assert sha(destination_path)==destination_sha;destination_proof={'path':str(destination_path),'sha256':destination_sha,'actual_exit0_runs':destination_runs,'compiled_body_checks':500,'root_verification_local_still_prior_R54':True}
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
assert len(members)==310 and sha(PRODUCT)==CURRENT and sha(OLD)==BASE
print(json.dumps({'schema':'R55-independent-control-link-final-audit','passed':True,'phase':'completed-product-copy / analysis-pending','product_phase_policy':'Original R54 producers305 retained at exact prior-product; actual currentR55 product310 checked independently; no relabeling','historical_product_phase':{'round':54,'files':305,'sha256':BASE,'verified_at':str(OLD)},'current_product_phase':{'round':55,'files':310,'sha256':CURRENT,'verified_at':str(PRODUCT)},'current_product_member_hashes':{'files':310,'all_size_and_sha256_matched':True,'manifest_member_records_sha256':hashlib.sha256(json.dumps(members,separators=(',',':')).encode()).hexdigest()},'historical_input_aliases':aliases,'historical_delivered_source_aliases':historical,'source_checks':list(sources.values()),'snapshot_checks':snapshots,'object_checks':list(objects.values()),'host_artifact_hash_checks':list(host_artifacts.values()),'stack_usage_hash_checks':[{'path':p,'sha256':h} for p,h in stack.items()],'source_freeze_checks':freeze,'destination_verification':destination_proof,'main_receipt_agreement':main,'full_native_stdout_capture':capture_record,'markdown_links':links,'package_files_excluding_generated_native_and_this_receipt':package,'package_file_count':len(package),'source_sha256':{str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(HELPER):sha(HELPER)},'initialized_data_or_other_original_callback_lookup_contents_read':False,'new_original_data_content_read':False,'opaque_constant_contents_or_individual_hash':False,'all_56_new_relocation_contracts_checked':True,'host_checker_executed':True,'original_executed':False,'target_executed':False,'emulated':False,'network':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
