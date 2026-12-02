"""Seal R41 service static/native receipts without executing target code."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):return json.loads((HERE/name).read_text(encoding="utf-8-sig"))
def main():
 names=["static-evidence.json","red-c.json","red-cpp.json","green-c.json","green-cpp.json","platform-bindings.json"]
 guard={};proofs=[];artifacts=[]
 for name in names:
  j=read(name);assert j["guards_unchanged"] and not any(j.get(k,False) for k in ("network","hardware","original_executed","authored_target_executed","emulation","BLE_operation"))
  for raw,digest in j["source_tool_sha256"].items():
   p=pathlib.Path(raw)
   if p==USER_MANIFEST:continue
   assert sha(p)==digest,(name,str(p));guard[str(p)]=digest
  if name=="static-evidence.json":
   assert j["pass"] and j["instructions"]==112 and j["body_bytes"]==328 and len(j["PC_pairs"])==5 and len(j["ROM_calls"])==17
   assert j["canonical_matches_fresh_r2"] and j["binary_bytes_match"] and not j["identity_chain_inspected"] and not j["opaque_callback_bodies_inspected"]
  elif name.startswith("red-"):
   assert not j["pass"] and j["expected_red"] and len(j["body_mismatches"])==1 and j["body"]["bytes"]==2 and not j["five_PC_pair_proofs"]
  elif name.startswith("green-"):
   assert j["pass"] and j["body"]["bytes"]==328 and len(j["five_PC_pair_proofs"])==5 and j["unit_relocations"]==39 and len(j["undefined"])==8 and len(j["exports"])==2
   assert not j["writable_allocated"] and j["allocated_nonexec_data_bytes"]==0 and j["body"]["all17_ROM_calls_and_state_operations_unmasked"]
  else:assert j["pass"]
  rows=j["records"] if name=="platform-bindings.json" else ([j] if "object" in j else [])
  for r in rows:
   obj=pathlib.Path(r["object"]);assert sha(obj)==r["object_sha256"] and obj.stat().st_size==r["object_bytes"];guard[str(obj)]=r["object_sha256"]
   artifacts.append({"proof":name,"mode":r["mode"],"role":"current-emitted-object","object":str(obj),"sha256":sha(obj),"bytes":obj.stat().st_size})
   if "old_object" in r:
    old=pathlib.Path(r["old_object"]);assert sha(old)==r["old_object_sha256"];guard[str(old)]=sha(old)
    artifacts.append({"proof":name,"mode":r["mode"],"role":"prior-R40-reference-object","object":str(old),"sha256":sha(old),"bytes":old.stat().st_size})
    assert len(r["global_definitions_including_hidden"])==26 and len(r["undefined"])==37 and r["relocations"]==257
    assert r["old_function_count"]==114 and len(r["old_functions_literal_bytes_preserved"])==114 and len(r["five_PC_pair_proofs"])==5
    assert r["old_vector_table"]["words"]==82 and r["old_vector_table"]["relocations"]==62 and r["old_vector_table"]["data_and_target_map_preserved"]
    assert r["all_old_allocated_nonexec_data_preserved_no_new_data"] and r["three_layouts_two_callbacks_remain_undefined"] and not r["RTC_semantics_independently_reviewed"]
    assert len(r["old_component_comparison"])==11 and sum(c["sha256_unchanged"] for c in r["old_component_comparison"])==9
    for c in r["old_component_comparison"]:
     if not c["sha256_unchanged"]:assert c["existing_function_bodies_preserved"]==7 and c["all_existing_relocations_preserved"] and c["allocated_nonexec_data_preserved"]
  proofs.append({"receipt":name,"sha256":sha(HERE/name),"pass":j["pass"],"expected_red":j.get("expected_red",False)})
 snapshots=read("snapshot-manifest.json");assert snapshots["native_copies"] and len(snapshots["files"])==6
 for r in snapshots["files"]:
  assert sha(pathlib.Path(r["source"]))==sha(pathlib.Path(r["snapshot"]))==r["sha256"]
  guard[r["source"]]=r["sha256"];guard[r["snapshot"]]=r["sha256"]
 platform_copies=read("platform-snapshot-manifest.json");assert len(platform_copies["items"])==28 and not platform_copies["original_bin_copied"]
 for r in platform_copies["items"]:
  assert sha(pathlib.Path(r["source"]))==sha(pathlib.Path(r["copy"]))==r["sha256"];guard[r["source"]]=r["sha256"];guard[r["copy"]]=r["sha256"]
 status=read("execution-status.json");assert status["verifier_processes_only"] and not status["original_or_authored_target_executed"]
 assert [r["exit_code"] for r in status["records"]]==[1,1,0,0] and all(r["status"]=="fulfilled" for r in status["records"])
 owned=[]
 for p in sorted(HERE.rglob("*")):
  rel=p.relative_to(HERE)
  if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in rel.parts) and rel.as_posix()!="final-audit.json":owned.append({"path":rel.as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)})
 assert all(sha(pathlib.Path(p))==d for p,d in guard.items()) and all(sha(HERE/p["receipt"])==p["sha256"] for p in proofs)
 static_manifest=read("static-evidence.json")["source_tool_sha256"][str(USER_MANIFEST)];current_manifest=sha(USER_MANIFEST)
 assert current_manifest==static_manifest=="a1d57d91ec8772141c70d4cb030bbf7694fa7ac01437a9e024fb4ae296cb62e4"
 objects=[{"object":p,"sha256":d,"bytes":pathlib.Path(p).stat().st_size} for p,d in sorted(guard.items()) if pathlib.Path(p).suffix==".o"]
 print(json.dumps({"schema":"R41-independent-service-init-final-seal","pass":True,"proof_receipts":proofs,"proof_receipt_count":len(proofs),"validated_selected_artifacts":artifacts,"current_emitted_selected_artifact_count":sum(r["role"]=="current-emitted-object" for r in artifacts),"prior_reference_selected_artifact_count":sum(r["role"]=="prior-R40-reference-object" for r in artifacts),"all_guarded_objects":objects,"all_guarded_object_count":len(objects),"RED_GREEN_native_copies":{"total":6,"source_header":4,"verifier":2},"platform_native_copies":{"total":28,"source_header_verifier":26,"compact_receipt":2},"owned_non_generated_files":owned,"owned_file_count_excluding_this_receipt":len(owned),"guarded_inputs_artifacts":guard,"guards_unchanged":True,"snapshots_equal_recorded_sources":True,"verifier_exit_codes":[1,1,0,0],"product_manifest":{"static_audit_sha256":static_manifest,"current_readonly_sha256":current_manifest,"matches_static_time":current_manifest==static_manifest,"product_written_by_this_worker":False,"parent_may_deliver_separately":True},"scope":{"original_instructions":112,"original_bytes":328,"independent_bodies":1,"PC_pair_proofs":5,"ROM_live_pointer_calls":17,"unit_whole_metadata_functions":15,"unit_whole_metadata_bytes":1930,"RTC_and_shared_alias_semantics_independently_reviewed":False,"old_R40_functions_literal_preserved":114,"old_observed_vector_words_preserved":82,"old_vector_relocation_targets_preserved":62,"old_raw_objects_per_language":11,"old_raw_SHA_unchanged_per_language":9,"changed_alias_objects_old_functions_preserved_per_language":14,"three_layouts_two_callbacks_remain_undefined":True,"identity_or_opaque_callback_body_inspected":False},"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"final_linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
