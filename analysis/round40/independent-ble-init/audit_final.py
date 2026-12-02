"""Seal R40 BLE-init/data receipts and artifacts read-only, without target runs."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):return json.loads((HERE/name).read_text(encoding="utf-8-sig"))
def main():
 names=["static-evidence.json","red-c.json","red-cpp.json","green-c.json","green-cpp.json","platform-bindings.json"]
 guard={};proofs=[];artifacts=[]
 for name in names:
  j=read(name);assert j["guards_unchanged"] and not j["network"] and not j["hardware"] and not j["original_executed"] and not j["emulation"] and not j.get("BLE_operation",False)
  for raw,digest in j["source_tool_sha256"].items():
   p=pathlib.Path(raw)
   # Parent can separately deliver R40; record rather than misattribute a later
   # product-manifest change to this worker, which writes only this evidence dir.
   if p==USER_MANIFEST:continue
   assert sha(p)==digest,(name,str(p));guard[str(p)]=digest
  if name=="static-evidence.json":assert j["pass"] and j["instructions"]==129 and j["body_bytes"]==390 and j["readonly_data"]["bytes"]==13 and not j["identity_chain_inspected"]
  elif name.startswith("red-"):assert not j["pass"] and j["expected_red"] and len(j["body_mismatches"])==2
  else:assert j["pass"]
  if "readonly13_proof" in j:assert j["readonly13_proof"]["present"] and j["readonly13_proof"]["bytes"]==13 and j["readonly13_proof"]["no_data_relocations"]
  records=j["records"] if name=="platform-bindings.json" else ([j] if "object" in j else [])
  for r in records:
   obj=pathlib.Path(r["object"]);assert sha(obj)==r["object_sha256"] and obj.stat().st_size==r["object_bytes"]
   guard[str(obj)]=r["object_sha256"];artifacts.append({"proof":name,"mode":r["mode"],"role":"current-emitted-object","object":str(obj),"sha256":r["object_sha256"],"bytes":r["object_bytes"]})
   if "old_object" in r:
    old=pathlib.Path(r["old_object"]);assert sha(old)==r["old_object_sha256"];guard[str(old)]=r["old_object_sha256"]
    artifacts.append({"proof":name,"mode":r["mode"],"role":"prior-R39-reference-object","object":str(old),"sha256":sha(old),"bytes":old.stat().st_size})
    assert r["readonly13"]["bytes"]==13 and r["readonly13"]["only_new_allocated_nonexec_data_bytes"]==13 and r["opaque_callbacks_and_layout_remain_undefined"]
  proofs.append({"receipt":name,"sha256":sha(HERE/name),"pass":j["pass"],"expected_red":j.get("expected_red",False)})
 snapshots=read("snapshot-manifest.json");assert snapshots["native_copies"] and len(snapshots["files"])==4
 for r in snapshots["files"]:
  assert sha(pathlib.Path(r["source"]))==sha(pathlib.Path(r["snapshot"]))==r["sha256"]
  guard[r["source"]]=r["sha256"];guard[r["snapshot"]]=r["sha256"]
 status=read("execution-status.json");assert status["verifier_processes_only"] and not status["original_or_authored_target_executed"]
 assert [r["exit_code"] for r in status["records"]]==[1,1,0,0] and all(r["status"]=="fulfilled" for r in status["records"])
 own=[]
 for p in sorted(HERE.rglob("*")):
  rel=p.relative_to(HERE)
  if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in rel.parts) and rel.as_posix()!="final-audit.json":own.append({"path":rel.as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)})
 assert all(sha(pathlib.Path(p))==d for p,d in guard.items())
 old=read("static-evidence.json")["source_tool_sha256"][str(USER_MANIFEST)];current=sha(USER_MANIFEST)
 print(json.dumps({"schema":"R40-independent-BLE-init-final-seal","pass":True,"proof_receipts":proofs,"proof_receipt_count":len(proofs),"validated_artifacts":artifacts,"current_emitted_artifact_count":sum(r["role"]=="current-emitted-object" for r in artifacts),"prior_reference_artifact_count":sum(r["role"]=="prior-R39-reference-object" for r in artifacts),"exact_native_source_snapshots":4,"owned_non_generated_files":own,"owned_file_count_excluding_this_receipt":len(own),"guarded_inputs_artifacts":guard,"guards_unchanged":True,"source_snapshots_equal_current_sources":True,"verifier_exit_codes":[1,1,0,0],"product_manifest":{"static_audit_sha256":old,"current_readonly_sha256":current,"matches_static_time":current==old,"product_written_by_this_worker":False,"parent_may_deliver_separately":True},"scope":{"original_instructions":129,"original_bytes":390,"independent_bodies":2,"literal_exact_wrapper":1,"relocation_aware_main":1,"direct_flow_proofs":6,"main_PC_pair_proofs":7,"readonly_original_bytes":13,"scheduler_semantics_independently_reviewed":False,"old_R39_functions_preserved":110,"old_observed_vector_words_preserved":82,"old_vector_relocation_targets_preserved":62,"opaque_callbacks_and_layout_remain_undefined":True,"identity_or_opaque_callback_body_inspected":False},"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"final_linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
