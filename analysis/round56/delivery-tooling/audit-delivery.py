"""Read-only R56 product, prior packages and optional published-analysis audit."""
import argparse,json,re,runpy,urllib.parse
from pathlib import Path
W=Path(__file__).resolve().parents[2]
S=W/'apk-analysis/tsl9-function-hardware/fifty-sixth-round'
ROOT=Path(r'C:\Users\locky\Documents\projects\re-tsl9')
def audit(published=False):
 native_scope=runpy.run_path(str(W/'exports/re-tsl9-r56/audit-native.py'))
 sha=native_scope['sha'];read=native_scope['read'];identity=native_scope['identity']
 native=native_scope['audit'](True);assert native['passed']
 expected='4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08'
 identity(ROOT/'export-manifest.json',expected)
 assert sha(S/'model-root/export-manifest.json')==expected
 product=read(ROOT/'export-manifest.json');assert product['round']==56 and len(product['files'])==315 and product['source_model_inputs']==224
 def member(root,row):
  p=(root/row['file']).resolve();assert p.is_relative_to(root.resolve())
  identity(p,row['sha256'],row['bytes'])
 for row in product['files']:
  member(ROOT,row);member(S/'model-root',row)
 baseline=read(S/'source-baseline.json')
 assert len(baseline['backups'])==8
 for row in baseline['backups']:member(S/'prior-product',row)
 identities=read(S/'prior-sealed-identities.json');assert len(identities)==66
 for row in identities:member(ROOT,row)
 prior_members=0
 for n in range(23,56):
  folder=ROOT/f'analysis/round{n}';pkg=read(ROOT/f'analysis/round{n}-package-manifest.json')
  names=set()
  for row in pkg['files']:
   assert row['file'] not in names;names.add(row['file']);member(folder,row);prior_members+=1
 verification=read(S/'destination-verification.json')
 assert verification['passed'] and verification['compiled_body_checks']==502 and len(verification['results'])==5 and all(x['exit_code']==0 for x in verification['results'])
 assert verification['product_manifest_sha256']==expected and not verification['native_bin']
 assert sha(S/'model-root/verification-local.json')==sha(S/'destination-verification.json')
 out=dict(schema='R56-published-readonly-audit' if published else 'R56-destination-readonly-audit',passed=True,product_files=315,source_model_inputs=224,preserved_backups=8,prior_sealed_packages=33,prior_package_members_verified=prior_members,compiled_body_checks=502,alias_body_checks_separate=8,native_audit=native,product_manifest_sha256=expected,goal_status='active',native_bin=False,target_executed=False,network=False,hardware=False)
 if not published:
  identity(ROOT/'verification-local.json',baseline['verification_sha256'])
  return out
 analysis=ROOT/'analysis/round56'
 pkgpath=W/'exports/re-tsl9-r56/package-manifest.json';pkg=read(pkgpath)
 identity(ROOT/'analysis/round56-package-manifest.json',sha(pkgpath))
 names=set()
 for row in pkg['files']:
  assert row['file'] not in names;names.add(row['file'])
  member(S,row);member(analysis,row)
 assert names=={p.relative_to(analysis).as_posix() for p in analysis.rglob('*')if p.is_file()}
 assert sum(x.startswith('prior-product/') for x in names)==8
 verification_sha=sha(S/'destination-verification.json')
 identity(ROOT/'verification-local.json',verification_sha);identity(analysis/'destination-verification.json',verification_sha)
 seals=read(S/'independent-seals.json');assert set(seals)=={'independent-callback-scope','independent-link-readiness'}
 independent=[]
 for folder,seal in seals.items():
  p=analysis/folder/'final-audit.json';identity(p,seal['sha256'],seal['bytes'])
  x=read(p);assert x.get('passed',x.get('pass')) is True
  independent.append(dict(folder=folder,**seal))
 docs=[ROOT/'README.md',ROOT/'FEATURE-COVERAGE.md',analysis/'README.md',analysis/'native-target-status.md']
 for folder in seals:
  docs.extend(p for n in ('README.md','contract.md','verification.md')if(p:=analysis/folder/n).exists())
 count=0
 for doc in docs:
  for raw in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',doc.read_text(encoding='utf-8-sig')):
   raw=raw.strip().split(' "',1)[0].strip('<>')
   if not raw or raw.startswith(('#','http:','https:','mailto:','app:','codex:')):continue
   raw=urllib.parse.unquote(raw.split('#',1)[0])
   if not raw:continue
   p=Path(raw)if Path(raw).is_absolute()else doc.parent/raw
   assert p.exists()or(W/raw).exists(),str(doc)+' -> '+raw
   count+=1
 delivery=ROOT/'analysis/round56-delivery.json';delivery_sha=None
 if delivery.exists():
  x=read(delivery);assert x['goal_status']=='active'and not x['native_bin']and x['readonly_final_audit']['passed']
  assert (x['product_manifest_sha256'],x['analysis_manifest_sha256'],x['verification_sha256'])==(expected,sha(pkgpath),verification_sha)
  delivery_sha=sha(delivery)
 out.update(analysis_files=len(names),analysis_manifest_sha256=sha(pkgpath),verification_sha256=verification_sha,independent_receipts=independent,local_markdown_links=count,delivery_receipt_sha256=delivery_sha)
 return out
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--published',action='store_true');args=parser.parse_args()
 print(json.dumps(audit(args.published)))
