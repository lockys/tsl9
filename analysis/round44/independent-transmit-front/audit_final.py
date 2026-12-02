"""Seal bounded R44 proof receipts, with explicit native/product phase identity."""
import argparse,hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
PRIOR_MANIFEST=ROUND/"prior-product/export-manifest.json"
ORIGINAL_MANIFEST="a72e130adfb3f618e3c879e801ba6affbfb2e4cd1335a60e0ef95ae5520dcb49"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--expected-current-manifest",required=True);a=ap.parse_args();current=sha(USER_MANIFEST);assert current==a.expected_current_manifest
 assert sha(PRIOR_MANIFEST)==ORIGINAL_MANIFEST;phase="sealed-before-parent-R44-product-copy" if current==ORIGINAL_MANIFEST else "sealed-after-parent-R44-product-copy-before-analysis-copy"
 names=["static-evidence.json","red-c.json","red-cpp.json","green-c.json","green-cpp.json","alias-red-c.json","alias-red-cpp.json","alias-green-c.json","alias-green-cpp.json","platform-bindings.json"]
 guard={str(USER_MANIFEST):current,str(PRIOR_MANIFEST):ORIGINAL_MANIFEST};proofs=[];artifacts=[];phase_bindings=[]
 for name in names:
  j=read(HERE/name);assert j["guards_unchanged"] and not any(j.get(k,False) for k in ("network","hardware","original_executed","authored_target_executed","emulation","CAN_SPI_operation"))
  for raw,digest in j["source_tool_sha256"].items():
   p=pathlib.Path(raw)
   if p==USER_MANIFEST and current!=digest:
    assert digest==ORIGINAL_MANIFEST and sha(PRIOR_MANIFEST)==digest;phase_bindings.append({"receipt":name,"reported_input":raw,"native_producer_phase_sha256":digest,"exact_original_input":str(PRIOR_MANIFEST),"not_substituted_with_current_product":True});guard[str(PRIOR_MANIFEST)]=digest
   else:assert sha(p)==digest,(name,str(p));guard[str(p)]=digest
  if name=="static-evidence.json":
   assert j["pass"] and j["instructions"]==217 and j["body_bytes"]==616 and len(j["PC_pairs"])==1 and len(j["direct_edges"])==5 and len(j["ROM_calls"])==3 and j["initial_product_baseline"]["files"]==249
   assert j["output_record"]["difference_bytes"]==600 and j["output_record"]["nominal32x12_bytes"]==384 and not j["output_record"]["alias_to_slots_or_new_allocation_proven"] and not j["dispatch_descriptor"]["length_clamp8_observed"]
  elif name.startswith("alias-"):
   assert j["parent_artifact_independently_parsed"] and not j["native_compilation_performed_by_this_checker"] and len(j["all_six_old_bodies_preserved"])==6 and j["all_old_relocations_preserved"] and not j["old_peripheral_semantics_newly_reviewed"]
   if name.startswith("alias-red-"):assert not j["pass"] and j["expected_red"] and len(j["only_failures"])==2 and not j["aliases"]
   else:assert j["pass"] and sorted(q["bytes"] for q in j["aliases"])==[26,92] and all(q["strong_GLOBAL_HIDDEN"] and q["same_section_value_size_body"] and not q["new_physical_body"] for q in j["aliases"])
  elif name.startswith("red-"):assert not j["pass"] and j["expected_red"] and len(j["body_mismatches"])==7 and all(b["bytes"]==2 for b in j["bodies"])
  elif name.startswith("green-"):
   assert j["pass"] and sum(b["bytes"] for b in j["bodies"])==616 and len(j["PC_pair_proofs"])==1 and len(j["direct_edge_proofs"])==5 and j["unit_relocations"]==37 and len(j["undefined"])==3
   assert not j["writable_allocated"] and not j["allocated_nonexec_data_bytes"] and sum(hi-lo for b in j["bodies"] for lo,hi in b["normalization_ranges"])==26
   c=next(x for x in j["direct_edge_proofs"] if x["original_site"]=="0xc632");assert c["bytes"]==2 and c["type"]==45 and c["rd"]==0 and c["tail"]
  else:assert j["pass"]
  rows=j["records"] if name=="platform-bindings.json" else ([j] if "object" in j else [])
  for r in rows:
   obj=pathlib.Path(r["object"]);assert sha(obj)==r["object_sha256"] and obj.stat().st_size==r["object_bytes"];guard[str(obj)]=r["object_sha256"];artifacts.append({"receipt":name,"mode":r["mode"],"role":"current-emitted-object","compiled_by_this_worker":name.startswith(("red-","green-")),"object":str(obj),"sha256":sha(obj),"bytes":obj.stat().st_size})
   if "old_object" in r:
    old=pathlib.Path(r["old_object"]);assert sha(old)==r["old_object_sha256"];guard[str(old)]=sha(old);artifacts.append({"receipt":name,"mode":r["mode"],"role":"prior-R43-reference","compiled_by_this_worker":False,"object":str(old),"sha256":sha(old),"bytes":old.stat().st_size})
   if name=="platform-bindings.json":
    assert len(r["global_definitions_including_hidden"])==37 and r["public_definition_count"]==32 and len(r["hidden_definitions"])==5 and len(r["undefined"])==36 and r["relocations"]==404
    assert r["old_physical_body_count"]==146 and r["old_named_function_count"]==149 and r["current_physical_body_count"]==163 and r["current_named_function_count"]==168 and len(r["old_named_functions_literal_bytes_preserved"])==149
    assert len(r["old_component_comparison"])==14 and sum(c["unchanged"] for c in r["old_component_comparison"])==13 and len(r["hidden_alias_proofs"])==5
    assert r["old_vector_table"]["words"]==82 and r["old_vector_table"]["relocations"]==62 and r["old_vector_table"]["data_and_target_map_preserved"] and r["allocated_nonexec_data_bytes"]==353 and r["all_old_allocated_nonexec_data_preserved_no_new_data"] and r["new_status_record_separate_UND_no_allocation_or_slots_alias"]
  proofs.append({"receipt":name,"sha256":sha(HERE/name),"pass":j["pass"],"expected_red":j.get("expected_red",False)})
 for name,count,aux in (("snapshot-manifest.json",6,1),("alias-snapshot-manifest.json",6,5)):
  j=read(HERE/name);assert len(j["files"])==count and len(j["auxiliary"])==aux
  for row in j["files"]+j["auxiliary"]:
   p,q=pathlib.Path(row["source"]),pathlib.Path(row["snapshot"]);assert sha(p)==sha(q)==row["sha256"];guard[str(p)]=guard[str(q)]=row["sha256"]
 j=read(HERE/"platform-snapshot-manifest.json");assert len(j["items"])==34 and not j["original_bin_copied"]
 for row in j["items"]:
  p,q=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(p)==sha(q)==row["sha256"];guard[str(p)]=guard[str(q)]=row["sha256"]
 status=read(HERE/"execution-status.json");assert status["verifier_processes_only"] and not status["original_or_authored_target_executed"]
 alias_status=read(HERE/"alias-execution-status.json");assert alias_status["parent_native_artifacts_independently_parsed"] and alias_status["checker_did_not_compile_or_execute_target"]
 for j in (status,alias_status):assert [r["exit_code"] for r in j["records"]]==[1,1,0,0] and all(r["status"]=="fulfilled" for r in j["records"])
 owned=[]
 for p in sorted(HERE.rglob("*")):
  rel=p.relative_to(HERE)
  if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in rel.parts) and rel.as_posix()!="final-audit.json":owned.append({"path":rel.as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)})
 assert all(sha(pathlib.Path(p))==d for p,d in guard.items()) and all(sha(HERE/p["receipt"])==p["sha256"] for p in proofs)
 objects=[{"object":p,"sha256":d,"bytes":pathlib.Path(p).stat().st_size} for p,d in sorted(guard.items()) if pathlib.Path(p).suffix==".o"]
 result={"schema":"R44-independent-transmit-front-final-seal","pass":True,"phase":phase,"proof_receipts":proofs,"proof_receipt_count":10,"validated_selected_artifacts":artifacts,"all_guarded_objects":objects,"all_guarded_object_count":len(objects),"owned_non_generated_files":owned,"owned_file_count_excluding_this_receipt":len(owned),"guarded_inputs_artifacts":guard,"native_input_phase_bindings":phase_bindings,"guards_unchanged":True,"unit_compilation_verifier_exit_codes":[1,1,0,0],"alias_artifact_verifier_exit_codes":[1,1,0,0],"alias_artifacts_not_compiled_by_this_checker":True,"native_copies":{"unit_RED_GREEN":6,"unit_auxiliary":1,"alias_RED_GREEN":6,"alias_auxiliary":5,"platform":34},"product_manifest":{"original_R43_and_prior_backup_sha256":ORIGINAL_MANIFEST,"actual_current_sha256":current,"initial249_file_attestation_preserved":True,"current_whole_product_audited_by_this_worker":False,"product_written_by_this_worker":False},"scope":{"original_instructions":217,"original_bytes":616,"independent_bodies":7,"external_PC_pairs":1,"direct_edges":5,"C632_tail_bytes":2,"C632_relocation_type":45,"ROM_operations_including_tail":3,"peer10_SPI_memset_semantics_independently_reviewed":False,"old_R43_physical_bodies_preserved":146,"old_R43_FUNC_names_preserved":149,"current_physical_bodies":163,"current_FUNC_names_including_aliases":168,"old_raw_SHA_unchanged_per_language":13,"changed_peripheral_six_old_bodies_and_relocations_preserved":True,"vector_words":82,"vector_targets":62,"readonly_bytes_preserved":353,"new_same_body_clock_alias_bytes":26,"new_same_body_enqueue_alias_bytes":92,"C28C_separate_UND_no_allocation_or_slots_alias":True,"physical_controller_or_vehicle_function_identified":False},"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"CAN_SPI_operation":False,"final_linked_image":False,"native_bin":False,"physical_abi_verified":False}
 print(json.dumps(result,indent=2))
if __name__=="__main__":main()
