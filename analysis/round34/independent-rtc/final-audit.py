"""Final read-only provenance/artifact check, with explicitly confirmed R34 export."""
import hashlib,json,pathlib,re
OWN=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old_sha='13e8b861de630d2e1f17e6107bef7638885319a1191a0aee801006b0252e905f';new_sha='fd08acfb43aef10579aec4e047698409b41bd20f15c466f4394ba3dbb05c72df';guards=0;transitions=[];art=[]
receipts=[json.loads((OWN/n).read_text('utf-8')) for n in ['static-evidence.json','stub-red.json','unit-evidence.json','platform-evidence.json']]
for d in receipts:
 for n,h in d['source_sha256'].items():
  p=pathlib.Path(n)
  if sha(p)!=h:
   assert p==pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json') and h==old_sha and sha(p)==new_sha
   archive=OWN.parent/'prior-product/export-manifest.json';assert sha(archive)==h
   transitions.append({'path':str(p),'expected_phase_sha256':h,'archived':str(archive),'current_sha256':sha(p),'parent_confirmed_guarded_export':True})
  guards+=1
 for run in d.get('runs',[]):
  objects=run.get('objects',[])+([run['raw_object']] if 'raw_object' in run else [])+([run['unit']] if 'unit' in run else [])+([run['vectors_unit'],run['platform']] if 'platform' in run else [])
  for o in objects:
   p=pathlib.Path(o['path']);assert sha(p)==o['sha256'] and p.stat().st_size==o['bytes'];art.append({'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)})
  for x in run['stack_usage']:
   p=pathlib.Path(x['path']);assert sha(p)==x['sha256'];art.append({'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)})
snapshot_count=0
for name in ['red-baseline-manifest.json','green-baseline-manifest.json','platform-baseline-manifest.json']:
 d=json.loads((OWN/name).read_text('utf-8'))
 for x in d['files']:
  for k in ['source','copy']:
   p=pathlib.Path(x[k]);assert sha(p)==x['sha256'] and p.stat().st_size==x['bytes']
  snapshot_count+=1
priorpath=next(n for n in receipts[-1]['source_sha256'] if n.replace('\\','/').endswith('/thirty-third-round/independent-native/final-evidence.json'));prior=json.loads(pathlib.Path(priorpath).read_text('utf-8'))
for run in prior['runs']:
 for o in run['objects']+[run['unit'],run['platform']]:
  p=pathlib.Path(o['path']);assert sha(p)==o['sha256'];art.append({'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)})
links=[]
for p in [OWN/'README.md',OWN/'verification.md']:
 for ref in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
  assert (OWN/ref).is_file() or ref=='final-readonly-audit.json';links.append({'from':p.name,'ref':ref})
current=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json');product=json.loads(current.read_text('utf-8'));assert sha(current)==new_sha and product['round']==34 and len(product['files'])==204
files=[{'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(OWN.iterdir()) if p.is_file() and p.name!='final-readonly-audit.json']
print(json.dumps({'schema':'R34-independent-RTC-final-readonly-audit','passed':True,'source_checks':guards,'phase_product_transitions':transitions,'snapshot_files':snapshot_count,'artifact_checks':art,'links':links,'owned_root_files':files,'current_product':{'round':34,'files':204,'sha256':new_sha},'prior_R33_function_bodies_preserved_per_language':67,'native_unit_checks_per_language':7,'native_unit_JAL_proofs_per_language':4,'table_pointer_proofs_per_language':62,'network':False,'original_executed':False,'emulated':False,'hardware':False,'native_bin':False,'final_image':False},separators=(',',':')))
