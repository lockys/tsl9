"""Final live input/artifact/link audit, with explicit product phase identity."""
import argparse,ast,hashlib,json,pathlib,re,struct
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');OLD=ROUND/'prior-product/export-manifest.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';BASELINE='2e032b6d56dc65bed51f76ece90f961fd9031cec453039a2e5e9d4989080f403'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--current-sha',default=BASELINE);ap.add_argument('--current-round',type=int,default=35);ap.add_argument('--current-files',type=int,default=209);args=ap.parse_args();assert re.fullmatch('[0-9a-f]{64}',args.current_sha)
assert sha(PRODUCT)==args.current_sha;current=json.loads(PRODUCT.read_text('utf-8'));assert current['round']==args.current_round and len(current['files'])==args.current_files;historical=PRODUCT if args.current_sha==BASELINE else OLD;assert sha(historical)==BASELINE
defs=[n for n in ast.parse(HELPER.read_text('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name in ('cstr','elf','sym','body')];exec(compile(ast.Module(body=defs,type_ignores=[]),str(HELPER),'exec'),globals())
source_checks=[];aliases=[];objects=[];elf_checks=[];stack_checks=[]
for name in ('static-evidence.json','stub-red.json','unit-evidence.json','platform-evidence.json'):
 receipt=json.loads((OWN/name).read_text('utf-8'))
 for raw_path,expected in receipt['source_sha256'].items():
  p=pathlib.Path(raw_path)
  if p==PRODUCT:assert expected==BASELINE and sha(historical)==expected;aliases.append({'receipt':name,'phase_hash':expected,'historical_verified_at':str(historical)});continue
  assert sha(p)==expected,(name,str(p));source_checks.append({'receipt':name,'path':str(p),'sha256':expected})
 for run in receipt.get('runs',[]):
  for item in run.get('objects',[])+[run[k] for k in ('raw_object','unit','platform') if k in run]:
   p=pathlib.Path(item['path']);assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes'];o=elf(p);assert len(o['relocations'])==item['relocation_count'] and o['exports']==item['exports'] and o['undefined']==item['undefined'] and not o['writable_allocated'];objects.append({'receipt':name,'language':run['language'],'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size});elf_checks.append({'path':str(p),'exports':len(o['exports']),'undefined':len(o['undefined']),'relocations':len(o['relocations']),'no_RELAX':True,'no_writable_allocated':True})
  for item in run.get('stack_usage',[]):assert sha(pathlib.Path(item['path']))==item['sha256'];stack_checks.append(item['path'])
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
platform=json.loads((OWN/'platform-evidence.json').read_text('utf-8'));unit=json.loads((OWN/'unit-evidence.json').read_text('utf-8'));stage_checks=[]
for run in platform['runs']:
 lang=run['language'];stage=json.loads((ROUND/('stage-image-platform-native-'+lang+'.json')).read_text('utf-8'));assert stage['object_sha256']==run['platform']['sha256'] and stage['object_bytes']==run['platform']['bytes'];assert len(run['prior_R35_functions_preserved'])==80 and len(run['vector_review']['slot_records'])==62 and run['reset_MEPC_entry_proof']['symbolically_resolves_to_18B_entry'];stage_checks.append({'language':lang,'main_and_independent_platform_identical':True,'sha256':run['platform']['sha256']})
for run in unit['runs']:
 stage=json.loads((ROUND/('stage-target-runtime-entry-native-'+run['language']+'.json')).read_text('utf-8'));assert stage['object_sha256']==run['unit']['sha256'] and stage['object_bytes']==run['unit']['bytes']
package=[]
for p in sorted(OWN.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(OWN)
 if any(x.startswith('native-') for x in rel.parts) or p.name=='final-audit.json':continue
 package.append({'path':rel.as_posix(),'sha256':sha(p),'bytes':p.stat().st_size})
assert sha(PRODUCT)==args.current_sha and sha(historical)==BASELINE
print(json.dumps({'schema':'R36-independent-current-input-artifact-link-audit','passed':True,'historical_product_aliases':aliases,'current_product':{'round':args.current_round,'files':args.current_files,'sha256':args.current_sha,'verified_separately':True},'invocation_parameters':vars(args),'source_checks':source_checks,'snapshot_checks':snapshots,'object_checks':objects,'fresh_ELF_checks':elf_checks,'stack_usage_hash_checks':stack_checks,'markdown_links':links,'main_receipt_agreement':stage_checks,'package_files_excluding_generated_native_and_this_receipt':package,'package_file_count':len(package),'source_sha256':{str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(HELPER):sha(HELPER)},'network':False,'original_executed':False,'hardware':False,'final_image':False},separators=(',',':')))
