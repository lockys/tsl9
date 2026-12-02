"""Final immutable-input/artifact/link audit; all external files read only."""
import hashlib,json,pathlib,re,subprocess
OWN=pathlib.Path(__file__).resolve().parent
ROOT=OWN.parents[3]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((OWN/'receipts.json').read_text('utf-8'))
checks=[];artifacts=[]
for run in r['host_red']+r['host_green']:
 for name,h in run['source_sha256'].items():
  p=pathlib.Path(name);assert digest(p)==h;checks.append({'path':str(p),'sha256':h})
 p=pathlib.Path(run['compiler']);assert digest(p)==run['compiler_sha256']
 p=pathlib.Path(run['exe']);assert digest(p)==run['exe_sha256'];artifacts.append({'path':str(p),'sha256':digest(p),'bytes':p.stat().st_size})
for name,h in r['native']['source_sha256'].items():
 p=pathlib.Path(name);assert digest(p)==h;checks.append({'path':str(p),'sha256':h})
for run in r['native']['runs']:
 for o in run['objects']+[run['bundle']]:
  p=pathlib.Path(o['path']);assert digest(p)==o['sha256'] and p.stat().st_size==o['bytes'];artifacts.append({'path':str(p),'sha256':digest(p),'bytes':p.stat().st_size})
manifest=json.loads((OWN/'red-baseline-manifest.json').read_text('utf-8'))
for x in manifest['files']:
 p=OWN/'red-baseline'/x['file'];assert digest(p)==x['sha256'] and p.stat().st_size==x['bytes']
links=[]
for p in OWN.glob('*.md'):
 for ref in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
  if '://' in ref or ref.startswith('#'):continue
  target=(p.parent/ref.split('#')[0]).resolve();assert target.exists() or target==OWN/'final-readonly-audit.json';links.append({'from':p.name,'reference':ref})
static=json.loads(subprocess.run(['C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe','-X','utf8','-B',str(OWN/'audit_static.py')],capture_output=True,text=True,encoding='utf-8',check=True).stdout)
original=json.loads((OWN/'evidence.json').read_text('utf-8'))
assert static['ranges']==original['ranges'] and static['callback_carrier']==original['callback_carrier']
owned=[]
for p in sorted(OWN.iterdir()):
 if p.is_file() and p.name!='final-readonly-audit.json':owned.append({'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)})
print(json.dumps({'schema':'R30-independent-final-current-input-artifact-link-audit','passed':True,'source_checks':len(checks),'artifact_checks':len(artifacts),'artifacts':artifacts,'links':links,'owned_authored_files':owned,'static_recheck':{'fresh_instruction_count':static['fresh_instruction_count'],'source_guards':static['source_guards'],'delivery_baseline':static['delivery_baseline'],'unchanged':static['unchanged']},'red_snapshot_files':len(manifest['files']),'network':False,'original_executed':False,'emulated':False,'hardware':False,'native_bin':False},separators=(',',':')))
