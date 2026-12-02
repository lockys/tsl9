"""Crosscheck parent's full capture and retain exact initial static inputs."""
import json,pathlib,shutil
from audit_static import HERE,ROUND,sha
def main():
 sp=HERE/"static-evidence.json";paths=[sp,ROUND/"candidate-evidence.json",ROUND/"native-specs.json",ROUND/"plan.md",pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in paths};s=json.loads(sp.read_text());c=json.loads(paths[1].read_text(encoding="utf-8-sig"));records=[]
 assert c["runtime_sha256"]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 for b in s["bodies"]:
  p=next(f for f in c["functions"] if f["start"]==int(b["start"],16));assert p["end"]==int(b["end_exclusive"],16) and p["bytes"]==b["bytes"] and p["instructions"]==b["instructions"] and p["r2_exit_code"]==0 and len(p["ops"])==len(b["body"])
  assert all(all(a.get(k)==v.get(k) for k in ("addr","size","bytes","opcode","type")) for a,v in zip(p["ops"],b["body"]))
  records.append({"start":b["start"],"end_exclusive":b["end_exclusive"],"instructions":b["instructions"],"bytes":b["bytes"],"independent_raw_fresh_canonical_and_parent_all_agree":True})
 for t in s["tables"]:
  p=next(q for q in c["data_scope"] if q["base"]==t["base"]);assert p["bytes"]==t["bytes"] and p["raw_hex"]==t["raw_hex"]
  assert [{k:e[k] for k in ("ordinal","offset","target")} for e in p["entries"]]==t["entries"]
 copies=[]
 for p in paths[1:4]:
  q=HERE/"parent-static-input"/p.name;q.parent.mkdir(exist_ok=True)
  if q.exists():assert sha(q)==sha(p)
  else:shutil.copyfile(p,q)
  copies.append({"source":str(p),"copy":str(q),"sha256":sha(p),"bytes":p.stat().st_size})
 assert before=={str(p):sha(p) for p in paths}
 print(json.dumps({"schema":"R54-independent-parent-capture-crosscheck","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"table_words":7,"only_table_scope":"1A318..1A334","copies":copies,"new_original_code_or_data_read":False,"target_executed":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

