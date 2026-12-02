"""Exact frozen input copies for independent native checks; no target execution."""
import json,pathlib,shutil
from hashlib import sha256
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent;MODEL=ROUND/"model-root/experiments/tsl9-contract-model"
def sha(p):return sha256(p.read_bytes()).hexdigest()
def copy(p,q,expected=None):
 p,q=p.resolve(),q.resolve();h=sha(p)
 if expected is not None:assert h==expected,(str(p),h,expected)
 q.parent.mkdir(parents=True,exist_ok=True)
 if q.exists():assert sha(q)==h
 else:shutil.copyfile(p,q)
 assert sha(p)==sha(q)==h
 return {"source":str(p),"copy":str(q),"sha256":h,"bytes":p.stat().st_size}
def main():
 rows=[];receipts=["native-green-corrected-c.json","native-green-corrected-cpp.json","native-red-corrected-c.json","native-red-corrected-cpp.json","native-alias-green-c.json","native-alias-green-cpp.json","native-alias-red-c.json","native-alias-red-cpp.json","platform-stage-c.json","platform-stage-cpp.json"]
 guards={}
 for n in receipts:
  p=ROUND/n;j=json.loads(p.read_text(encoding="utf-8-sig"));rows.append(copy(p,HERE/"parent-receipts"/n))
  if "green" in n or "platform-stage" in n:
   for path,h in j["source_sha256"].items():
    q=pathlib.Path(path).resolve()
    if q.is_relative_to(MODEL.resolve()):
     if q in guards:assert guards[q]==h
     guards[q]=h
 for p,h in guards.items():rows.append(copy(p,HERE/"green-input"/p.relative_to(MODEL.resolve()),h))
 for origin,name in (("native-red-input","red-input"),("native-alias-red-input","alias-red-input")):
  for p in sorted((ROUND/origin).rglob("*")):
   if p.is_file():rows.append(copy(p,HERE/name/p.relative_to(ROUND/origin)))
 for name in ("plan.md","candidate-evidence.json","native-specs.json"):
  rows.append(copy(ROUND/name,HERE/"parent-input"/name))
 for p in (ROUND/"historical-producer").iterdir():
  if p.is_file():rows.append(copy(p,HERE/"historical-producer"/p.name))
 for m in ("c","cpp"):
  j=json.loads((HERE/"parent-receipts"/("native-red-corrected-"+m+".json")).read_text())
  for path,h in j["source_sha256"].items():
   if path.endswith("target_dispatch.c"):assert sha(HERE/"red-input/src/target_dispatch.c")==h
 print(json.dumps({"schema":"R52-independent-frozen-input-snapshot","pass":True,"items":rows,"parent_declared_source_freeze":True,"original_or_rebuilt_target_executed":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

