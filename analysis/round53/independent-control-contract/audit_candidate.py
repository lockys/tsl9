"""Compare retained independent raw/canonical capture to parent's bounded capture."""
import json,pathlib,shutil
from audit_static import HERE,ROUND,sha
def main():
 sp=HERE/"static-evidence.json";cp=ROUND/"candidate-evidence.json";np=ROUND/"native-specs.json";plan=ROUND/"plan.md";initial=ROUND/"historical-producer/plan-before-rf-alias.md"
 before={str(p):sha(p) for p in (sp,cp,np,plan,initial,pathlib.Path(__file__).resolve())};s=json.loads(sp.read_text());c=json.loads(cp.read_text(encoding="utf-8-sig"))
 oldplan=next(h for p,h in s["source_tool_sha256"].items() if p.endswith("plan.md"));assert sha(initial)==oldplan and c["runtime_sha256"]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc" and c["canonical_sha256"]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 records=[]
 for b in s["bodies"]:
  p=next(f for f in c["functions"] if f["start"]==int(b["start"],16));assert p["end"]==int(b["end_exclusive"],16) and p["bytes"]==b["bytes"] and p["instructions"]==b["instructions"] and p["r2_exit_code"]==0 and len(p["ops"])==len(b["body"])
  assert all(all(a.get(k)==v.get(k) for k in ("addr","size","bytes","opcode","type")) for a,v in zip(p["ops"],b["body"]))
  records.append({"start":b["start"],"end_exclusive":b["end_exclusive"],"instructions":b["instructions"],"bytes":b["bytes"],"independent_raw_fresh_canonical_and_parent_all_agree":True})
 copies=[]
 for p,name in ((cp,"candidate-evidence.json"),(np,"native-specs.json"),(plan,"plan.md"),(initial,"plan-before-rf-alias.md")):
  q=HERE/"parent-static-input"/name;q.parent.mkdir(exist_ok=True)
  if q.exists():assert sha(q)==sha(p)
  else:shutil.copyfile(p,q)
  assert sha(p)==sha(q)
  copies.append({"source":str(p),"copy":str(q),"bytes":p.stat().st_size,"sha256":sha(p)})
 assert before=={str(p):sha(p) for p in (sp,cp,np,plan,initial,pathlib.Path(__file__).resolve())}
 print(json.dumps({"schema":"R53-independent-parent-capture-crosscheck","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"copies":copies,"initial_static_plan_exact_preimage":str(initial),"initial_static_plan_sha256":oldplan,"new_original_code_or_data_read":False,"target_executed":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

