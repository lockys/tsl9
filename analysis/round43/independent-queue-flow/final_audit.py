"""R43 final read-only source/artifact/link audit with explicit product phases."""
import argparse,ast,hashlib,json,pathlib,re,struct
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');OLD=ROUND/'prior-product/export-manifest.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';PIN=FH/'thirty-third-round/independent-native/final-evidence.json';BASELINE='06c2b17e2e93ecc2a65dafeda4a39943407f079472aac02bfc52d9db1d0d69ba'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--current-sha',default=BASELINE);ap.add_argument('--current-round',type=int,choices=(42,43),default=42);ap.add_argument('--current-files',type=int,default=244);args=ap.parse_args();assert re.fullmatch('[0-9a-f]{64}',args.current_sha);assert sha(PRODUCT)==args.current_sha;current=json.loads(PRODUCT.read_text('utf-8'));assert current['round']==args.current_round and len(current['files'])==args.current_files;historical=PRODUCT if args.current_sha==BASELINE else OLD;assert sha(historical)==BASELINE;h=json.loads(historical.read_text('utf-8'));assert h['round']==42 and len(h['files'])==244
assert sha(HELPER)==json.loads(PIN.read_text('utf-8'))['source_sha256'][str(HELPER)];defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals());source_checks={};product_aliases=[];objects={};stack={}
for name in ('static-evidence.json','stub-red.json','unit-evidence.json','platform-evidence.json'):
 receipt=json.loads((OWN/name).read_text('utf-8'))
 for raw_path,expected in receipt['source_sha256'].items():
  p=pathlib.Path(raw_path);effective=p
  if p==PRODUCT:assert receipt['product_baseline']=={'round':42,'files':244,'sha256':BASELINE} and expected==BASELINE;effective=historical;product_aliases.append({'receipt':name,'producer_phase':42,'sha256':expected,'verified_at':str(effective)})
  assert sha(effective)==expected,(name,str(p));key=(str(effective),expected);source_checks.setdefault(key,{'path':str(effective),'sha256':expected,'receipts':[]})['receipts'].append(name)
 for run in receipt.get('runs',[]):
  for item in run.get('objects',[])+[run[k] for k in ('raw_object','unit','platform') if isinstance(run.get(k),dict)]:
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
  assert not re.match(r'\w+://',target);q=(p.parent/target.split('#')[0]).resolve();assert q.exists() and q.is_relative_to(OWN);links.append({'document':name,'target':target,'exists':True})
platform=json.loads((OWN/'platform-evidence.json').read_text('utf-8'));unit=json.loads((OWN/'unit-evidence.json').read_text('utf-8'));capture=OWN/'native-output/platform-run.json';assert json.loads(capture.read_text('utf-8'))==platform;capture_record={'path':str(capture),'sha256':sha(capture),'bytes':capture.stat().st_size,'complete_JSON_equal_to_retained_receipt':True};stage_checks=[]
for kind,receipt,stem in [('platform',platform,'stage-image-platform-native-'),('unit',unit,'stage-target-rf-queue-native-')]:
 for run in receipt['runs']:
  stage_path=ROUND/(stem+run['language']+'.json');stage=json.loads(stage_path.read_text('utf-8'));item=run[kind];assert stage['passed'] and stage['object_sha256']==item['sha256'] and stage['object_bytes']==item['bytes'];p=pathlib.Path(stage['object']);assert sha(p)==item['sha256'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects[str(p)]={'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True};stage_checks.append({'kind':kind,'language':run['language'],'receipt_path':str(stage_path),'receipt_sha256':sha(stage_path),'main_and_independent_object_identical':True,'object_sha256':item['sha256']})
  if kind=='platform':assert len(run['prior_R42_physical_function_bodies_preserved'])==135 and len(run['prior_R42_hidden_alias_bodies_preserved'])==2 and len(run['prior_twelve_raw_objects_unchanged'])==12 and run['sgpio_raw_changed_only_for_alias']==['target_scheduler_gpio'] and len(run['vector_review']['slot_records'])==62 and run['reset_MEPC_entry_proof']['symbolically_resolves_to_18B_entry'] and run['no_new_queue_allocated_nonexecutable_or_writable_data']
  else:assert not [s for s in o['sections'] if s['size'] and s['flags']&2 and not s['flags']&4]
OPCODE_FILE=OWN/'selected-opcodes.json';op=json.loads(OPCODE_FILE.read_text('utf-8'));st=json.loads((OWN/'static-evidence.json').read_text('utf-8'));rem=next(r for f in st['ranges'] for r in f['records'] if r['addr']==0x1762e);w=int.from_bytes(bytes.fromhex(rem['bytes']),'little');assert op['signed_REM']['bytes']==rem['bytes'] and w&127==0x33 and (w>>12)&7==6 and w>>25==1 and op['signed_REM']['fields']=={'opcode':51,'rd':15,'funct3':6,'rs1':15,'rs2':14,'funct7':1};assert all(int(x['selected_input_mask'],16)&int(x['unknown_byte_mask'],16)==0 and x['intersection']==0 for x in op['partial_stack_word_selections'])
package=[]
for p in sorted(OWN.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(OWN)
 if any(x.startswith('native-') for x in rel.parts) or p.name=='final-audit.json':continue
 package.append({'path':rel.as_posix(),'sha256':sha(p),'bytes':p.stat().st_size})
assert sha(PRODUCT)==args.current_sha and sha(historical)==BASELINE
print(json.dumps({'schema':'R43-independent-final-input-artifact-link-audit','passed':True,'product_phase_policy':'only original R42 producer phase and explicitly supplied current identity','producer_product_phase':{'round':42,'files':244,'sha256':BASELINE,'verified_at':str(historical),'native_producers_preserved':True},'current_product_phase':{'round':args.current_round,'files':args.current_files,'sha256':args.current_sha,'verified_at':str(PRODUCT)},'invocation_parameters':vars(args),'product_phase_aliases':product_aliases,'source_checks':list(source_checks.values()),'snapshot_checks':snapshots,'object_checks':list(objects.values()),'stack_usage_hash_checks':[{'path':p,'sha256':h} for p,h in stack.items()],'full_native_stdout_capture':capture_record,'selected_opcode_and_mask_proof':{'passed':True,'path':str(OPCODE_FILE),'sha256':sha(OPCODE_FILE)},'markdown_links':links,'main_receipt_agreement':stage_checks,'package_files_excluding_generated_native_and_this_receipt':package,'package_file_count':len(package),'source_sha256':{str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(HELPER):sha(HELPER)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'final_image':False},separators=(',',':')))
