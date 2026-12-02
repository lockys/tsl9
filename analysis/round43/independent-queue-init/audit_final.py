"""Seal R43 scoped static/native/alias evidence read-only after parent copy."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
OLD_MANIFEST=ROUND/"prior-product/export-manifest.json"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def main():
 names=["static-evidence.json","red-c.json","red-cpp.json","green-c.json","green-cpp.json","alias-red-c.json","alias-red-cpp.json","alias-green-c.json","alias-green-cpp.json","platform-bindings.json"]
 guard={};proofs=[];artifacts=[]
 for name in names:
  j=read(HERE/name);assert j["guards_unchanged"] and not any(j.get(k,False) for k in ("network","hardware","original_executed","authored_target_executed","emulation","BLE_operation"))
  for raw,digest in j["source_tool_sha256"].items():
   p=pathlib.Path(raw);assert sha(p)==digest,(name,str(p));guard[str(p)]=digest
  if name=="static-evidence.json":
   assert j["pass"] and j["instructions"]==161 and j["body_bytes"]==450 and len(j["PC_pairs"])==10 and len(j["direct_edges"])==10 and len(j["ROM_calls"])==6
   s=j["producer_stack"];assert s["flags_a2"]==15 and s["copy_length_a4"]==2 and s["copy_source_range"]==[12,13] and not s["other_stack_bytes_in_proved_copy"] and len(j["callee_contract_auxiliary_existing_R42_anchors"])==5
  elif name.startswith("alias-"):
   assert len(j["all_old_bodies_preserved"])==7 and j["all_old_relocations_preserved"] and not j["old_scheduler_semantics_newly_reviewed"]
   if name.startswith("alias-red-"):assert not j["pass"] and j["expected_red"] and not j["alias_present"] and j["only_failures"]==["required-hidden-alias-missing"]
   else:assert j["pass"] and j["alias_proof"]["same_section_value_size_body"] and j["alias_proof"]["bytes"]==300 and not j["alias_proof"]["new_physical_body"]
  elif name.startswith("red-"):assert not j["pass"] and j["expected_red"] and len(j["body_mismatches"])==6 and all(b["bytes"]==2 for b in j["bodies"])
  elif name.startswith("green-"):
   assert j["pass"] and sum(b["bytes"] for b in j["bodies"])==450 and len(j["PC_pair_proofs"])==10 and len(j["direct_edge_proofs"])==10 and j["unit_relocations"]==58 and len(j["undefined"])==6
   assert not j["writable_allocated"] and not j["allocated_nonexec_data_bytes"] and sum(hi-lo for b in j["bodies"] for lo,hi in b["normalization_ranges"])==120
   ss=[p for p in j["PC_pair_proofs"] if p["self_reference"]];assert len(ss)==1 and ss[0]["original_site"]=="0x174ba" and ss[0]["same_actual_AUIPC_anchor"]
  else:assert j["pass"]
  rows=j["records"] if name=="platform-bindings.json" else ([j] if "object" in j else [])
  for r in rows:
   obj=pathlib.Path(r["object"]);assert sha(obj)==r["object_sha256"] and obj.stat().st_size==r["object_bytes"];guard[str(obj)]=r["object_sha256"];artifacts.append({"receipt":name,"mode":r["mode"],"role":"current-emitted","object":str(obj),"sha256":sha(obj),"bytes":obj.stat().st_size})
   if "old_object" in r:
    old=pathlib.Path(r["old_object"]);assert sha(old)==r["old_object_sha256"];guard[str(old)]=sha(old);artifacts.append({"receipt":name,"mode":r["mode"],"role":"prior-R42-reference","object":str(old),"sha256":sha(old),"bytes":old.stat().st_size})
   if name=="platform-bindings.json":
    assert len(r["global_definitions_including_hidden"])==31 and r["public_definition_count"]==28 and len(r["hidden_definitions"])==3 and len(r["undefined"])==39 and r["relocations"]==367
    assert r["old_physical_body_count"]==135 and r["old_named_function_count"]==137 and r["current_physical_body_count"]==146 and r["current_named_function_count"]==149 and len(r["old_named_functions_literal_bytes_preserved"])==137
    assert len(r["old_component_comparison"])==13 and sum(c["unchanged"] for c in r["old_component_comparison"])==12 and len(r["hidden_alias_proofs"])==3
    assert r["old_vector_table"]["words"]==82 and r["old_vector_table"]["relocations"]==62 and r["old_vector_table"]["data_and_target_map_preserved"] and r["allocated_nonexec_data_bytes"]==353 and r["all_old_allocated_nonexec_data_preserved_no_new_data"]
  proofs.append({"receipt":name,"sha256":sha(HERE/name),"pass":j["pass"],"expected_red":j.get("expected_red",False)})
 for filename,count in (("snapshot-manifest.json",6),("alias-snapshot-manifest.json",6)):
  manifest=read(HERE/filename);assert len(manifest["files"])==count
  for row in manifest["files"]+manifest["auxiliary"]:
   a,b=pathlib.Path(row["source"]),pathlib.Path(row["snapshot"]);assert sha(a)==sha(b)==row["sha256"];guard[str(a)]=guard[str(b)]=row["sha256"]
 manifest=read(HERE/"platform-snapshot-manifest.json");assert len(manifest["items"])==32 and not manifest["original_bin_copied"]
 for row in manifest["items"]:
  a,b=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(a)==sha(b)==row["sha256"];guard[str(a)]=guard[str(b)]=row["sha256"]
 for name in ("execution-status.json","alias-execution-status.json"):
  j=read(HERE/name);assert j["verifier_processes_only"] and not j["original_or_authored_target_executed"] and [r["exit_code"] for r in j["records"]]==[1,1,0,0] and all(r["status"]=="fulfilled" for r in j["records"])
 correction=read(HERE/"caller-contract-correction.json");assert correction["caller_values"]["a2_flags"]==15 and correction["caller_values"]["a4_copy_bytes"]==2 and not correction["native_code_or_oracle_masks_changed"]
 historical_map={str(HERE/"audit_static.py"):HERE/"superseded-call-contract/audit_static.py",str(HERE/"static-evidence.json"):HERE/"superseded-call-contract/static-evidence.json",str(USER_MANIFEST):OLD_MANIFEST};historical_receipts=[]
 for row in correction["superseded_receipts"]:
  p=pathlib.Path(row["snapshot"]);assert sha(p)==row["sha256"];guard[str(p)]=sha(p)
  if p.suffix==".json":
   j=read(p)
   if "source_tool_sha256" in j:
    for raw,d in j["source_tool_sha256"].items():
     actual=historical_map.get(raw,pathlib.Path(raw));assert sha(actual)==d,(p.name,raw);guard[str(actual)]=d
    historical_receipts.append(p.name)
   if "object" in j:
    obj=pathlib.Path(j["object"]);assert sha(obj)==j["object_sha256"];guard[str(obj)]=sha(obj)
 initial=read(HERE/"initial-red-metadata-diagnostic.json");assert initial["not_counted_as_behavior_RED"] and sha(pathlib.Path(initial["initial_verifier"]))==initial["sha256"]
 guard[initial["initial_verifier"]]=initial["sha256"]
 for row in initial["compiled_objects"]:p=pathlib.Path(row["path"]);assert sha(p)==row["sha256"];guard[str(p)]=row["sha256"]
 diagnostic=read(HERE/"parent-self-reference-diagnostic.json");preimage=HERE/"parent-diagnostic-self-source.c";preimage_sha=sha(preimage);assert preimage_sha=="00cb41c4341f7c16f97aab26942b32ecd2ab026420bd89cc396c6a3bb53393d2" and preimage.stat().st_size==33329
 source_guards=diagnostic["receipt"]["source_sha256"];reported=[p for p in source_guards if p.endswith("target_rf_queue.c")];assert len(reported)==1 and source_guards[reported[0]]==preimage_sha;guard[str(preimage)]=preimage_sha
 for raw,d in source_guards.items():
  actual=preimage if raw==reported[0] else pathlib.Path(raw);assert sha(actual)==d;guard[str(actual)]=d
 current=sha(USER_MANIFEST);prior=sha(OLD_MANIFEST);assert current=="a72e130adfb3f618e3c879e801ba6affbfb2e4cd1335a60e0ef95ae5520dcb49" and prior=="06c2b17e2e93ecc2a65dafeda4a39943407f079472aac02bfc52d9db1d0d69ba"
 owned=[]
 for p in sorted(HERE.rglob("*")):
  rel=p.relative_to(HERE)
  if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in rel.parts) and rel.as_posix()!="final-audit.json":owned.append({"path":rel.as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)})
 assert all(sha(pathlib.Path(p))==d for p,d in guard.items()) and all(sha(HERE/p["receipt"])==p["sha256"] for p in proofs)
 objects=[{"object":p,"sha256":d,"bytes":pathlib.Path(p).stat().st_size} for p,d in sorted(guard.items()) if pathlib.Path(p).suffix==".o"]
 result={"schema":"R43-independent-queue-init-final-seal","pass":True,"phase":"sealed-after-parent-R43-product-copy-before-analysis-delivery","proof_receipts":proofs,"proof_receipt_count":10,"validated_selected_artifacts":artifacts,"all_guarded_objects":objects,"all_guarded_object_count":len(objects),"owned_non_generated_files":owned,"owned_file_count_excluding_this_receipt":len(owned),"guarded_inputs_artifacts":guard,"guards_unchanged":True,"unit_verifier_exit_codes":[1,1,0,0],"alias_verifier_exit_codes":[1,1,0,0],"native_copies":{"unit_RED_GREEN":6,"unit_auxiliary":3,"alias_RED_GREEN":6,"alias_auxiliary":5,"platform":32},"caller_contract_correction":{"confirmed_a2_flags":15,"confirmed_a4_copy_bytes":2,"copy_source_range":[12,13],"superseded_receipts_validated_only_as_history":historical_receipts,"native_source_or_oracle_masks_changed":False,"initial_RED_metadata_failures_excluded_from_behavior_RED":True},"historical_self_reference_source":{"reported_current_path":reported[0],"exact_preimage":str(preimage),"sha256":preimage_sha,"current_GREEN_not_substituted":True},"product_manifest":{"initial_R42_and_prior_backup_sha256":prior,"actual_current_R43_sha256":current,"parent_reported_current_files":249,"parent_reported_inputs":184,"initial244_file_attestation_preserved":True,"current_whole_product_audited_by_this_worker":False,"product_written_by_this_worker":False},"scope":{"original_instructions":161,"original_bytes":450,"independent_bodies":6,"I_form_PC_pairs":10,"S_form_PC_pairs":0,"direct_edges":10,"ROM_operations_including_tail":6,"auxiliary_previously_reviewed_callee_anchors":5,"peer_five_body_semantics_independently_reviewed":False,"old_R42_physical_bodies_preserved":135,"old_R42_FUNC_names_preserved":137,"current_physical_bodies":146,"current_FUNC_names_including_aliases":149,"old_raw_SHA_unchanged_per_language":12,"changed_sgpio_seven_old_bodies_and_relocations_preserved":True,"vector_words":82,"vector_targets":62,"readonly_bytes_preserved":353,"strong_hidden_same_body_scheduler_alias_bytes":300,"opaque_data_and_c612_remain_UND":True},"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"final_linked_image":False,"native_bin":False,"physical_abi_verified":False}
 print(json.dumps(result,indent=2))
if __name__=="__main__":main()
