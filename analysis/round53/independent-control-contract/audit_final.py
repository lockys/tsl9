"""One final read-only guard; output authored seal data for apply_patch."""
import hashlib,json,pathlib
from elf_control import HERE,BIN,sha
from verify_platform import read
ROOT=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9");ROUND=HERE.parent
CURRENT="41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac";PRIOR="5cdd19911baf3caab35127fa5f481433e6c82fc7f57d97b5bd8dd78821574125"
def main():
 assert not (HERE/"final-audit.json").exists(),"Final seal already exists; do not rewrite"
 guards={};bindings=[]
 def guard(p,want=None):
  p=pathlib.Path(p).resolve();h=sha(p)
  if want is not None:assert h==want,(str(p),h,want)
  if str(p) in guards:assert guards[str(p)]==h
  guards[str(p)]=h;return h
 copies=read(HERE/"input-snapshot.json")["items"]+read(HERE/"platform-snapshot.json")["items"]+read(HERE/"phase-input-copies.json")["items"]
 aliases={}
 for row in copies:
  guard(row["source"],row["sha256"]);guard(row["copy"],row["sha256"]);aliases.setdefault(row["sha256"],[]).append(pathlib.Path(row["copy"]))
 def source_guards(j,receipt):
  for field in ("source_tool_sha256","source_sha256"):
   for path,digest in j.get(field,{}).items():
    p=pathlib.Path(path).resolve()
    if sha(p)==digest:guard(p,digest);continue
    if p==ROOT/"export-manifest.json" and digest==PRIOR:q=ROUND/"prior-product/export-manifest.json";reason="actual original R52 producer; exact prior-product manifest"
    elif p==ROUND/"plan.md":q=ROUND/"historical-producer/plan-before-rf-alias.md";reason="initial static plan exact preimage before shared alias resolution"
    else:
     candidates=[q for q in aliases.get(digest,[]) if q.name==p.name]
     assert candidates,(path,digest,str(receipt))
     q=candidates[0];reason="frozen historical RED preimage explicitly snapshot-authenticated"
    guard(q,digest);bindings.append({"receipt":str(receipt.relative_to(HERE)),"original_path":str(p),"original_sha256":digest,"resolved_exact_preimage":str(q),"reason":reason})
 def artifact(row):
  p=pathlib.Path(row["object"]);guard(p,row["object_sha256"])
  if "object_bytes" in row:assert p.stat().st_size==row["object_bytes"]
  for x in row.get("components",[]):artifact(x)
  for f,d in (("raw_component","raw_component_sha256"),):
   if f in row:guard(row[f],row[d])
 proofnames=["static-evidence.json","candidate-comparison.json","red-c.json","red-cpp.json","green-c.json","green-cpp.json","platform-c.json","platform-cpp.json","alias.json","counterexamples.json"];proofs=[]
 for name in proofnames:
  p=HERE/name;guard(p);j=read(p)
  if name.startswith("red-"):assert not j["pass"] and j["expected_red"] and j["actual_checker_exit_code"]==1 and len(j["body_mismatches"])==8
  else:assert j["pass"]
  source_guards(j,p)
  if "object" in j:artifact(j)
  for key in ("unit_link_records","alias_records","records"):
   for x in j.get(key,[]):
    if "object" in x:artifact(x)
  proofs.append({"file":name,"sha256":sha(p),"pass":j["pass"],"expected_red":j.get("expected_red",False),"actual_checker_exit_code":j.get("actual_checker_exit_code",0)})
 for p in sorted((HERE/"parent-receipts").glob("*.json")):
  j=read(p);guard(p);source_guards(j,p);artifact(j)
  for row in j.get("components",[]):artifact(row)
 old=ROUND.parent/"fifty-second-round"
 for mode in ("c","cpp"):
  p=old/("platform-stage-"+mode+".json");guard(p);artifact(read(p))
 manifestpath=ROOT/"export-manifest.json";guard(manifestpath,CURRENT);m=read(manifestpath);assert m["round"]==53 and m["source_model_inputs"]==215 and len(m["files"])==300 and m["prior_manifest_sha256"]==PRIOR
 checked=[]
 for row in m["files"]:
  p=(ROOT/row["file"]).resolve();assert p.is_relative_to(ROOT.resolve()) and p.is_file() and p.stat().st_size==row["bytes"];guard(p,row["sha256"]);checked.append(row)
 prior=ROUND/"prior-product/export-manifest.json";guard(prior,PRIOR);pm=read(prior);assert len(pm["files"])==295 and pm["source_model_inputs"]==212
 verification=ROOT/"verification-local.json";vh=guard(verification);assert vh==guard(ROUND/"prior-product/verification-local.json")=="ec9ef8b790d4942438fb5f1949fedcb9541764c0a056206eb585af26df5a5335"
 cp=read(ROUND/"product-copy-receipt.json");guard(ROUND/"product-copy-receipt.json");assert cp["passed"] and cp["product_files"]==300 and cp["source_model_inputs"]==215 and cp["preserved_backups"]==8 and cp["manifest_sha256"]==CURRENT
 dp=ROUND/"destination-verification.json";guard(dp);d=read(dp);assert d["passed"] and d["product_manifest_sha256"]==CURRENT and len(d["results"])==5 and d["compiled_body_checks"]==472
 destination=[]
 for row in d["results"]:
  assert row["exit_code"]==0 and row["receipt"]["passed"];x=row["receipt"];destination.append({"key":row["key"],"exit_code":0,"passed":True,"object_sha256":x.get("object_sha256"),"body_checks":x.get("dispatch_bodies_checked",0)})
  if "object" in x:artifact(x)
 guard(BIN,"32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc")
 ownfiles=[];objects=[]
 for p in sorted(HERE.rglob("*")):
  if not p.is_file() or p.name=="final-audit.json":continue
  assert "__pycache__" not in p.parts
  row={"file":p.relative_to(HERE).as_posix(),"bytes":p.stat().st_size,"sha256":guard(p)}
  (objects if p.suffix.lower() in (".o",".obj") else ownfiles).append(row)
 assert all(sha(pathlib.Path(p))==h for p,h in guards.items())
 product_paths={(ROOT/row["file"]).resolve() for row in checked}
 exportguards={p:h for p,h in guards.items() if not pathlib.Path(p).is_relative_to(HERE) and pathlib.Path(p) not in product_paths}
 print(json.dumps({"schema":"R53-independent-control-contract-final-audit","pass":True,"sealed":True,"phase":"after-product-copy/before-analysis-copy","current_product":{"root":str(ROOT),"files":300,"model_inputs":215,"manifest_sha256":CURRENT,"all_member_sizes_hashes_verified":True,"members":checked,"preserved_backups":8},"historical_initial_static_native_producer":{"files":295,"model_inputs":212,"manifest_sha256":PRIOR,"exact_prior_product_manifest":str(prior),"not_relabelled_current":True},"root_verification":{"sha256":vh,"phase":"R52 historical; analysis copy not yet performed","matches_exact_prior_product":True},"destination_actual_R53":{"aggregate_sha256":sha(dp),"results":destination,"compiled_body_checks":472,"all_exit0":True},"proofs":proofs,"historical_source_guard_bindings":bindings,"source_tool_artifact_sha256":exportguards,"own_and_current_product_members_guarded_by_separate_complete_tables":True,"guards_unchanged":True,"own_nongenerated_members":ownfiles,"own_nongenerated_file_count_excluding_final":len(ownfiles),"own_nongenerated_file_count_including_final":len(ownfiles)+1,"own_native_artifacts":objects,"own_native_artifact_count":len(objects),"scope":{"functions":8,"instructions":104,"body_bytes":284,"external_JAL_edges":8,"rd1":4,"rd0_tails":4,"internal_CJ":2,"PC_pairs":8,"I_pairs":6,"S_pairs":2,"new_original_data_content_reads":[],"1041A_and1051C":"opaque addresses only; no body/type/ABI claim"},"limits":["No ROM4004C/indirect/105C8 implementation or physical effects proved","No pointer/span validity or saved-register ABI proved","No physical MCU/PCB/ROM/RAM/GP/IRQ/stack/final placement/image/OTA proved"],"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},separators=(",",":")))
if __name__=="__main__":main()



