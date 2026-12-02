"""Exact frozen platform dependency copies, no native execution."""
import json,pathlib
from snapshot_inputs import HERE,ROUND,MODEL,copy
def main():
 rows=[];guards={}
 for m in ("c","cpp"):
  p=ROUND/("platform-stage-"+m+".json");j=json.loads(p.read_text(encoding="utf-8-sig"));rows.append(copy(p,HERE/"parent-receipts"/p.name))
  for path,h in j["source_sha256"].items():
   q=pathlib.Path(path).resolve()
   if q.is_relative_to(MODEL.resolve()):guards[q]=h
 for p,h in guards.items():rows.append(copy(p,HERE/"platform-input"/p.relative_to(MODEL.resolve()),h))
 print(json.dumps({"schema":"R54-independent-platform-frozen-inputs","pass":True,"items":rows},separators=(",",":")))
if __name__=="__main__":main()



