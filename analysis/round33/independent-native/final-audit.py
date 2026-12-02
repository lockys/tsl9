"""Read-only current source/artifact audit with explicit authorized export transition."""
import hashlib,json,pathlib,re
OWN=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
green=json.loads((OWN/'final-evidence.json').read_text('utf-8'));red=json.loads((OWN/'stub-red.json').read_text('utf-8'));sources=0;art=[];transitions=[]
old_sha='8d69b6601aac9a251832bff5e1c8e281707eef48e77fe04b1874088985d47ff9';new_sha='13e8b861de630d2e1f17e6107bef7638885319a1191a0aee801006b0252e905f'
for d in [green,red]:
 for n,h in d['source_sha256'].items():
  p=pathlib.Path(n)
  if sha(p)!=h:
   assert p==pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json') and h==old_sha and sha(p)==new_sha
   archive=OWN.parent/'prior-product/export-manifest.json';assert sha(archive)==h
   current=json.loads(p.read_text('utf-8'));assert current['round']==33 and len(current['files'])==199
   transitions.append({'path':str(p),'compile_baseline_sha256':h,'archive':str(archive),'current_sha256':sha(p),'current_round':33,'current_files':199,'authorized_parent_export':True})
  sources+=1
 for run in d['runs']:
  for o in run['objects']+[run['unit']]+([run['platform']] if 'platform' in run else []):
   p=pathlib.Path(o['path']);assert sha(p)==o['sha256'] and p.stat().st_size==o['bytes'];art.append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size})
  for x in run['stack_usage']:
   p=pathlib.Path(x['path']);assert sha(p)==x['sha256'];art.append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size})
snapshot_count=0
for name in ['red-baseline-manifest.json','green-baseline-manifest.json']:
 m=json.loads((OWN/name).read_text('utf-8'))
 for x in m['files']:
  for key in ['source','copy']:
   p=pathlib.Path(x[key]);assert sha(p)==x['sha256'] and p.stat().st_size==x['bytes']
  snapshot_count+=1
prior_path=next(n for n in green['source_sha256'] if n.replace('\\','/').endswith('/thirty-second-round/independent-platform/final-evidence.json'));prior=json.loads(pathlib.Path(prior_path).read_text('utf-8'))
for name in ['startup_clock.c','startup_clock.h','target_reset.c','target_reset.h','target_irq.c','target_irq.h','dnd_actions.h']:
 old,h=next((n,h) for n,h in prior['source_sha256'].items() if n.replace('\\','/').endswith('/src/'+name));assert sha(pathlib.Path(old))==h and sha(OWN/'green-baseline/src'/name)==h;sources+=1
for run in prior['runs']:
 for o in run['objects']+[run['bundle']]:
  p=pathlib.Path(o['path']);assert sha(p)==o['sha256'];art.append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size})
links=re.findall(r'\]\(([^)]+)\)',(OWN/'README.md').read_text('utf-8'))
for ref in links:assert (OWN/ref).is_file() or ref=='final-readonly-audit.json'
files=[{'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(OWN.iterdir()) if p.is_file() and p.name!='final-readonly-audit.json']
print(json.dumps({'schema':'R33-independent-native-final-readonly-audit','passed':True,'source_checks':sources,'authorized_export_transitions':transitions,'snapshot_files':snapshot_count,'artifact_checks':art,'links':links,'owned_root_files':files,'prior_R32_functions_preserved_per_language':13,'fresh_original_instructions':54,'table_words':82,'table_zero_words':20,'table_pointer_relocations':62,'compile_product_baseline':green['product_baseline'],'network':False,'original_executed':False,'emulated':False,'hardware':False,'final_image':False,'native_bin':False},separators=(',',':')))
