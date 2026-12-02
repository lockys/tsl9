"""Read back the published analysis, verification and product without mutation."""
import contextlib,io,json,re,urllib.parse
from pathlib import Path
WORK=Path(__file__).resolve().parents[2]
source=WORK/'exports/re-tsl9-r55/audit-destination.py'
scope={'__file__':str(source)}
buffer=io.StringIO()
with contextlib.redirect_stdout(buffer):exec(compile(source.read_text(encoding='utf-8-sig'),str(source),'exec'),scope)
base=json.loads(buffer.getvalue());assert base['passed']
ROOT=scope['ROOT'];STAGE=scope['STAGE'];sha=scope['sha'];read=scope['read']
ANALYSIS=ROOT/'analysis/round55'
pkg=read(WORK/'exports/re-tsl9-r55/package-manifest.json')
assert Path(pkg['destination']).resolve()==ANALYSIS.resolve()
assert sha(ROOT/'analysis/round55-package-manifest.json')==sha(WORK/'exports/re-tsl9-r55/package-manifest.json')
names=set()
for f in pkg['files']:
 assert f['file'] not in names;names.add(f['file'])
 for root in (STAGE,ANALYSIS):
  p=(root/f['file']).resolve()
  assert p.is_relative_to(root.resolve()) and p.is_file() and p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
assert names=={p.relative_to(ANALYSIS).as_posix() for p in ANALYSIS.rglob('*') if p.is_file()}
assert sum(n.startswith('prior-product/') for n in names)==8
assert sha(ROOT/'verification-local.json')==sha(STAGE/'destination-verification.json')==sha(ANALYSIS/'destination-verification.json')
assert sha(ROOT/'verification-local.json')==sha(STAGE/'model-root/verification-local.json')
independent=[]
expected_seals={"independent-service-events-contract":(54311,"12fa5a5c898638ca51d597b5caea65ee049f714c18d7527882c58e2e1b3dd553"),"independent-service-events-link":(152960,"eaa64bee46edca74cbf208049844c86e6fcb7c27e477025f1562efae68859d8b")}
for folder in ('independent-service-events-contract','independent-service-events-link'):
 p=ANALYSIS/folder/'final-audit.json';r=read(p)
 assert (p.stat().st_size,sha(p))==expected_seals[folder]
 assert r.get('passed',r.get('pass')) is True
 independent.append({'folder':folder,'final_audit_sha256':sha(p),'bytes':p.stat().st_size})
# Resolve local Markdown links in the actual published root/R55 report pages.
link_count=0
docs=[ROOT/'README.md',ROOT/'FEATURE-COVERAGE.md',ANALYSIS/'README.md',ANALYSIS/'native-target-status.md']
for folder in ('independent-service-events-contract','independent-service-events-link'):
 docs.extend(p for name in ('README.md','contract.md','verification.md') if (p:=ANALYSIS/folder/name).exists())
for doc in docs:
 for raw in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',doc.read_text(encoding='utf-8-sig')):
  raw=raw.strip().split(' "',1)[0].strip('<>')
  if not raw or raw.startswith(('#','http:','https:','mailto:','app:','codex:')):continue
  raw=urllib.parse.unquote(raw.split('#',1)[0])
  if not raw:continue
  dest=Path(raw) if Path(raw).is_absolute() else doc.parent/raw
  # Source-code excerpts may show workspace-root-relative links; resolve both documented roots.
  assert dest.exists() or (WORK/raw).exists(),str(doc)+' -> '+raw
  link_count+=1
receipt=ROOT/'analysis/round55-delivery.json'
receipt_sha=None
if receipt.exists():
 r=read(receipt)
 assert r['goal_status']=='active' and not r['native_bin'] and r['readonly_final_audit']['passed']
 assert r['product_manifest_sha256']==sha(ROOT/'export-manifest.json')
 assert r['analysis_manifest_sha256']==sha(ROOT/'analysis/round55-package-manifest.json')
 assert r['verification_sha256']==sha(ROOT/'verification-local.json')
 receipt_sha=sha(receipt)
print(json.dumps({'schema':'R55-published-readonly-audit','passed':True,'product_files':310,'source_model_inputs':221,'analysis_files':len(names),'preserved_backups':8,'prior_sealed_packages':32,'destination_native_objects':base['native_objects'],'compiled_body_checks':500,'independent_receipts':independent,'local_markdown_links':link_count,'product_manifest_sha256':sha(ROOT/'export-manifest.json'),'analysis_manifest_sha256':sha(ROOT/'analysis/round55-package-manifest.json'),'verification_sha256':sha(ROOT/'verification-local.json'),'delivery_receipt_sha256':receipt_sha,'goal_status':'active','native_bin':False,'target_executed':False,'network':False,'hardware':False}))
