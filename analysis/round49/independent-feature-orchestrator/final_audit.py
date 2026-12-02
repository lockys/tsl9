"""R49 final source/artifact/link audit; only explicitly admitted product phases."""
import argparse,ast,hashlib,json,pathlib,re,struct
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');OLD=ROUND/'prior-product/export-manifest.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';BASELINE='c7a1feb9890de244496474650b448ea2fa5c0b531a92291762bd135e9b1cd823'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--current-sha',default=BASELINE);ap.add_argument('--current-round',type=int,choices=(48,49),default=48);ap.add_argument('--current-files',type=int,default=274);args=ap.parse_args();assert re.fullmatch('[0-9a-f]{64}',args.current_sha);assert sha(PRODUCT)==args.current_sha;current=json.loads(PRODUCT.read_text('utf-8'));assert current['round']==args.current_round and len(current['files'])==args.current_files;historical=PRODUCT if args.current_sha==BASELINE else OLD;assert sha(historical)==BASELINE;h=json.loads(historical.read_text('utf-8'));assert h['round']==48 and len(h['files'])==274
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals());source_checks={};product_aliases=[];objects={};stack={}
for name in ('static-evidence.json','red-evidence.json','unit-evidence.json','platform-evidence.json'):
 receipt=json.loads((OWN/name).read_text('utf-8'))
 for raw_path,expected in receipt['source_sha256'].items():
  p=pathlib.Path(raw_path);effective=p
  if p==PRODUCT:assert receipt['product_baseline']=={'round':48,'files':274,'sha256':BASELINE} and expected==BASELINE;effective=historical;product_aliases.append({'receipt':name,'producer_phase':48,'sha256':expected,'verified_at':str(effective)})
  assert sha(effective)==expected,(name,str(p));key=(str(effective),expected);source_checks.setdefault(key,{'path':str(effective),'sha256':expected,'receipts':[]})['receipts'].append(name)
 for run in receipt.get('runs',[]):
  artifacts=run.get('objects',[])+[run[k] for k in ('raw_object','unit','platform') if isinstance(run.get(k),dict)]+[x['object'] for x in run.get('alias_probe_RED_GREEN',[])]+[a for x in run.get('alias_probe_RED_GREEN',[]) for a in x.get('raw_objects',[])]
  for item in artifacts:
   p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True}
  for item in run.get('stack_usage',[]):assert sha(pathlib.Path(item['path']))==item['sha256'];stack[item['path']]=item['sha256']
snapshots=[]
for phase in ('red','green','platform'):
 m=json.loads((OWN/(phase+'-baseline-manifest.json')).read_text('utf-8'))
 for x in m['files']:assert sha(pathlib.Path(x['copy']))==x['sha256'] and sha(pathlib.Path(x['source']))==x['sha256']
 snapshots.append({'phase':phase,'files':len(m['files']),'source_and_copy_unchanged':True})
links=[]
for name in ('README.md','verification.md'):
 p=OWN/name
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
  assert not re.match(r'\w+://',target);q=(p.parent/target.split('#')[0]).resolve();assert q.is_relative_to(OWN) and (q.exists() or q==OWN/'final-audit.json');links.append({'document':name,'target':target,'exists_or_this_receipt':True})
platform=json.loads((OWN/'platform-evidence.json').read_text('utf-8'));unit=json.loads((OWN/'unit-evidence.json').read_text('utf-8'));red=json.loads((OWN/'red-evidence.json').read_text('utf-8'));assert red['actual_exit']==1 and red['failed_body_checks']==54 and not red['passed'] and unit['actual_exit']==0 and unit['passed'];capture=OWN/'native-output/platform-run.json';assert json.loads(capture.read_text('utf-8'))==platform;capture_record={'path':str(capture),'sha256':sha(capture),'bytes':capture.stat().st_size,'complete_JSON_equal_to_retained_receipt':True};stage_checks=[]
for kind,receipt,stem in [('platform',platform,'stage-image-platform-native-'),('unit',unit,'stage-target-feature-init-native-')]:
 for run in receipt['runs']:
  stage_path=ROUND/(stem+run['language']+'.json');stage=json.loads(stage_path.read_text('utf-8'));item=run[kind];assert stage['passed'] and stage['object_sha256']==item['sha256'] and stage['object_bytes']==item['bytes'];p=pathlib.Path(stage['object']);assert sha(p)==item['sha256'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True};stage_checks.append({'kind':kind,'language':run['language'],'receipt_path':str(stage_path),'receipt_sha256':sha(stage_path),'main_and_independent_object_identical':True,'object_sha256':item['sha256']})
  opaque=sym(o,'tsl9_runtime_unported_aeec');assert not opaque['section'] and opaque['size']==0
  if kind=='platform':
   protected=sym(o,'__tsl9_settings_default_1a334');assert not protected['section'] and protected['size']==0
  if kind=='platform':assert len(run['prior_R48_physical_function_bodies_preserved'])==200 and len(run['prior_R48_hidden_alias_bodies_preserved'])==14 and len(run['prior_eighteen_raw_objects_unchanged'])==18 and run['tx_raw_changed_only_for_alias']==['target_can_transmit'] and len(run['vector_review']['slot_records'])==62 and run['reset_MEPC_entry_proof']['symbolically_resolves_to_18B_entry'] and run['no_new_allocated_nonexecutable_or_writable_data'] and [x['size'] for x in run['new_peripheral_alias_binding']]==[18] and [x['actual_exit'] for x in run['alias_probe_RED_GREEN']]==[1,0]
  else:assert not [s for s in o['sections'] if s['size'] and s['flags']&2 and not s['flags']&4] and run['review']['failure_count']==0 and len(run['review']['call_proofs'])==27 and len(run['review']['PC_pair_proofs'])==16 and {x['HI_addend'] for x in run['review']['PC_pair_proofs']}=={0,-4}
freeze_checks=[]
for name,key in [('native-freeze-unit.json','source_sha256'),('native-freeze-platform.json','source_sha256')]:
 p=ROUND/name;d=json.loads(p.read_text('utf-8'))
 for source,expected in d[key].items():assert sha(pathlib.Path(source))==expected
 freeze_checks.append({'path':str(p),'sha256':sha(p),'fixed_files':len(d[key]),'all_unchanged':True})
package=[]
for p in sorted(OWN.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(OWN)
 if any(x.startswith('native-') for x in rel.parts) or p.name=='final-audit.json':continue
 package.append({'path':rel.as_posix(),'sha256':sha(p),'bytes':p.stat().st_size})
members=[]
for item in current['files']:
 p=(PRODUCT.parent/item['file']).resolve();assert p.is_relative_to(PRODUCT.parent) and p.stat().st_size==item['bytes'] and sha(p)==item['sha256'];members.append([item['file'],item['bytes'],item['sha256']])
assert len(members)==args.current_files and sha(PRODUCT)==args.current_sha and sha(historical)==BASELINE
print(json.dumps({'schema':'R49-independent-final-input-artifact-link-audit','passed':True,'phase':'completed-product-copy / analysis-pending' if args.current_round==49 else 'R48-product / R49-analysis-pending','product_phase_policy':'only originalR48 producer and explicitly supplied currentidentity; no rewritten native receipts','producer_product_phase':{'round':48,'files':274,'sha256':BASELINE,'verified_at':str(historical),'native_producers_preserved':True},'current_product_phase':{'round':args.current_round,'files':args.current_files,'sha256':args.current_sha,'verified_at':str(PRODUCT)},'current_product_member_hashes':{'files':len(members),'all_size_and_sha256_matched':True,'manifest_member_records_sha256':hashlib.sha256(json.dumps(members,separators=(',',':')).encode()).hexdigest()},'invocation_parameters':vars(args),'product_phase_aliases':product_aliases,'source_checks':list(source_checks.values()),'snapshot_checks':snapshots,'object_checks':list(objects.values()),'stack_usage_hash_checks':[{'path':p,'sha256':h} for p,h in stack.items()],'full_native_stdout_capture':capture_record,'source_freeze_checks':freeze_checks,'markdown_links':links,'main_receipt_agreement':stage_checks,'package_files_excluding_generated_native_and_this_receipt':package,'package_file_count':len(package),'source_sha256':{str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(HELPER):sha(HELPER)},'protected_constant_contents_accessed':False,'protected_constant_single_hash_computed':False,'AEEC_callback_body_decoded':False,'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False,'final_image':False},separators=(',',':')))
