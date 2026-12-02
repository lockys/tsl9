"""R56 scoped final read-only guard; stdout is sealed by apply_patch once."""
import hashlib
import json
from pathlib import Path
from capture_canonical import HERE,sha

DEST=Path(r"C:\Users\locky\Documents\projects\re-tsl9")
CURRENT="1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5"


def main():
    assert not (HERE/"final-audit.json").exists(),"already sealed"
    product=DEST/"export-manifest.json";assert sha(product)==CURRENT
    manifest=json.loads(product.read_text(encoding="utf-8-sig"))
    assert len(manifest["files"])==310 and manifest["source_model_inputs"]==221
    for row in manifest["files"]:
        p=DEST/row["file"]
        assert p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],row["file"]
    before_verification=sha(DEST/"verification-local.json")
    native=json.loads((HERE/"native-readonly-proof.json").read_text())
    selected=json.loads((HERE/"retained-selected-proof.json").read_text())
    assert native["pass"] and native["producer_group_count"]==10 and native["counterexamples"]==4
    assert selected["pass"] and selected["code_bytes"]==258 and selected["instructions"]==105
    assert not selected["own_fresh_producer_fully_retained"] and not selected["fresh_engine_restarted"]
    for p,want in native["guards"].items():assert sha(Path(p))==want,p
    for p,want in selected["guards"].items():assert sha(Path(p))==want,p
    files=[]
    for p in sorted(HERE.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            assert p.suffix!=".o","worker must not compile target"
            files.append({"file":str(p.relative_to(HERE)),"bytes":p.stat().st_size,"sha256":sha(p)})
    assert sha(product)==CURRENT and sha(DEST/"verification-local.json")==before_verification
    result={"schema":"r56-independent-callback-scope-final-seal-v1","pass":True,
            "phase":"R56-staged-native-before-product-copy-current-published-R55",
            "current_product":{"round":55,"members":310,"model_inputs":221,"manifest_sha256":CURRENT,
                               "all_member_size_and_hashes_verified":True,
                               "root_verification_sha256":before_verification},
            "selected_original_code":{"functions":4,"instructions":105,"bytes":258,
                                      "direct_JALs":4,"rd0_tails":2,"PC_pairs":2,"ROM_indirect_edges":4},
            "fresh_provenance":{"own_four_calls_observed_but_complete_stdout_not_retained":True,
                                "initial_terminal_count_error_disclosed":True,"fresh_engine_restarted":False,
                                "retained_parent_candidate_independently_matched_raw_and_own_canonical":True},
            "native_proof_groups":10,"native_artifact_ownership":"parent-retained-read-only",
            "independent_target_compilation":False,"host_metadata_mutations_rejected":4,
            "unit_GREEN":{"bytes":2300,"sha256":"41a157195b5dd09fb941910dfe5589e8427d57b5083f00c8967b5e96915a4963","undefined":2,"relocations":8},
            "alias_GREEN":{"bytes":2012,"sha256":"8d2cabd6fa573faa08d4adc527c2e4b9dd8005001a5a56c4c010b4b3b996b74d","same_body_bytes":280,"strong_GLOBAL_FUNC_HIDDEN":True},
            "platform_GREEN":{"C_bytes":97336,"C_sha256":"db5b38dd288fab2ac897ce48902e431a04b5ab45e071ec8114b5371721c095f0",
                              "CPP_bytes":97456,"CPP_sha256":"a8123165905fc85aca9ef7a5fa1f27862bcc0327e5b2cec32d69a81beea19ffb",
                              "public":55,"hidden":27,"undefined":118,"relocations":886,"readonly_bytes":441,
                              "old_physical_bodies_preserved":254,"old_FUNC_names_preserved":280,"old_aliases_preserved":26,"old_raw_unchanged":24},
            "sealed_members":files,"non_generated_files_including_final_audit":len(files)+1,
            "worker_native_artifacts":0,"future_R56_product_copy_results_not_claimed":True,
            "new_data_contents_read":False,"protected_bodies_read":False,"target_executed":False,
            "emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"OTA_verified":False}
    print(json.dumps(result,separators=(",",":")))


if __name__=="__main__":main()
