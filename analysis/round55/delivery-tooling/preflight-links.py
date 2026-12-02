"""Read-only projected Markdown links before publishing R55 analysis."""
import json,re,urllib.parse
from pathlib import Path
W=Path(__file__).resolve().parents[2]
S=W/'apk-analysis/tsl9-function-hardware/fifty-fifth-round'
R=Path(r'C:\Users\locky\Documents\projects\re-tsl9')
A=R/'analysis/round55'
docs=[(S/'model-root/README.md',R/'README.md'),(S/'model-root/FEATURE-COVERAGE.md',R/'FEATURE-COVERAGE.md'),(S/'README.md',A/'README.md'),(S/'native-target-status.md',A/'native-target-status.md')]
for folder in ('independent-service-events-contract','independent-service-events-link'):
 for name in ('README.md','contract.md','verification.md'):
  p=S/folder/name
  if p.exists():docs.append((p,A/folder/name))
count=0
missing=[]
for source,destination in docs:
 for raw in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',source.read_text(encoding='utf-8-sig')):
  raw=raw.strip().split(' "',1)[0].strip('<>')
  if not raw or raw.startswith(('#','http:','https:','mailto:','app:','codex:')):continue
  raw=urllib.parse.unquote(raw.split('#',1)[0])
  if not raw:continue
  p=(Path(raw) if Path(raw).is_absolute() else destination.parent/raw).resolve()
  if p.is_relative_to(A.resolve()):p=S/p.relative_to(A.resolve())
  if not (p.exists() or (W/raw).exists()):missing.append(str(source)+' -> '+raw)
  count+=1
assert not missing, json.dumps(missing)
print(json.dumps({'schema':'R55-projected-links-preflight','passed':True,'documents':len(docs),'local_links':count,'network':False,'target_executed':False}))

