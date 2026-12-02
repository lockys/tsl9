"""R57 read-only source/artifact/product guard; seal stdout once afterward."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
DEST=Path(r"C:\Users\locky\Documents\projects\re-tsl9")
CURRENT="4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08"
ROOT_VERIFY="39c5c7e7cb53422adfbe60ba9fe2b6cd91f4474d6dc00875a815cb1a2adcb41b"


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))


def main():
    assert not (HERE/"final-audit.json").exists(),"already sealed"
    manifest=DEST/"export-manifest.json";assert sha(manifest)==CURRENT
    product=load(manifest);assert len(product["files"])==315 and product["source_model_inputs"]==224 and product["round"]==56
    for row in product["files"]:
        p=DEST/row["file"];assert p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],row["file"]
    assert sha(DEST/"verification-local.json")==ROOT_VERIFY
    sources={name:load(HERE/("source-"+name+".json")) for name in ("summary","gp","callbacks","rom0","rom1","rom2","rom3","rom4")}
    checks=[*sources.values(),load(HERE/"gp-elf-evidence.json"),load(HERE/"critical-witnesses.json"),load(HERE/"decoder-countercases.json")]
    guard={}
    for check in checks:
        assert check["pass"]
        for p,want in check["guards"].items():
            if p in guard:assert guard[p]==want
            guard[p]=want
    assert all(sha(Path(p))==want for p,want in guard.items())
    assert len({v["full_intermediate_rows_sha256"] for v in sources.values()})==1
    loads=[r for i in range(5) for r in sources["rom"+str(i)]["loads"]]
    transfers=[r for i in range(5) for r in sources["rom"+str(i)]["transfers"]]
    assert len(loads)==len({r["index"] for r in loads})==178 and len(transfers)==176
    assert sum(r["unbroken_local_load_to_transfer"] for r in transfers)==104
    assert len(sources["summary"]["numeric_ROM_slots"])==30 and not sources["summary"]["critical_callback_writer_candidates"]
    assert len(sources["gp"]["memory_loads"])==72 and len(sources["gp"]["resolved_GP_stores"])==39
    assert len(sources["callbacks"]["loads"])==len(sources["callbacks"]["transfers"])==3
    gp=checks[-3]
    for result in gp["results"]:
        assert result["instructions_scanned"]==7050 and result["executable_bytes"]==20252
        assert not result["unknown_decodings"] and not result["executable_bytes_without_FUNC_owner"]
        writes=result["gp_destination_instructions"];assert len(writes)==1 and writes[0]["owners"]==[{"symbol":"tsl9_reset_entry","function_offset":0}]
    critical=checks[-2];assert all(len(r["callback_chains"])==3 and len(r["compiled_source_inputs_match_current_product"])==26 for r in critical["results"])
    counter=checks[-1];assert counter["count"]==6 and all(c["pass"] for c in counter["cases"])
    files=[]
    for p in sorted(HERE.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            assert p.suffix!=".o"
            files.append({"file":str(p.relative_to(HERE)),"bytes":p.stat().st_size,"sha256":sha(p)})
    assert sha(manifest)==CURRENT and sha(DEST/"verification-local.json")==ROOT_VERIFY
    print(json.dumps({"schema":"r57-independent-provider-witness-final-seal-v1","pass":True,
                      "phase":"R57-static-witness-analysis-before-product-copy-current-published-R56",
                      "current_product":{"round":56,"members":315,"model_inputs":224,"manifest_sha256":CURRENT,
                                         "root_verification_sha256":ROOT_VERIFY,"all_member_size_and_hashes_verified":True},
                      "source_scope":{"native_C_units":26,"asm_blocks":247,"ROM_numeric_slots":30,"ROM_load_sites":178,
                                      "source_ROM_transfer_bindings":176,"no_intervening_call_branch_after_load":104,
                                      "all_indirect_transfers_this_parser":188,"prior186_is_different_parser_profile_not_native_progress":True,
                                      "unbound_indirect_transfers":9,"GP_memory_loads":72,"resolved_GP_stores":39,
                                      "unresolved_base_stores":651,"critical_provider_writer_candidates":0},
                      "ELF_GP_destination_scope":{"C_instructions":7050,"CPP_instructions":7050,"each_executable_bytes":20252,
                                                  "unknown_encodings":0,"FUNC_owner_gaps":0,"GP_destinations_each":1,
                                                  "only_symbol":"tsl9_reset_entry","contextrestore_and_LLE_do_not_save_restore_GP":True,
                                                  "resident_ROM_or_unported_GP_retention_not_proved":True},
                      "local_native_callback_chains":3,"low_RAM8_consumer_not_found_in_bounded_source_scan":True,
                      "reset_original_range_relationships":{"low_RAM0_4_8":"outside-data-and-BSS","conditional_GP384_20004180":"inside-BSS",
                                                            "effect_requires_matching_final_layout_and_loop_completion":True},
                      "resident_handoff":{"JAL_rd":0,"unresolved_symbol":"__tsl9_rom_entry","original_candidate":"0x40000",
                                          "MEPC_runtime_entry_write_proved_local":True,"startup_MRET_execution_not_proved":True},
                      "bounded_decoder_countercases":6,"all_countercases_passed":True,
                      "all_external_proof_guards_verified":len(guard),"sealed_members":files,
                      "non_generated_files_including_final_audit":len(files)+1,"worker_native_artifacts":0,
                      "no_new_native_implementation_claimed":True,"actual_provider_pointer_values_read":False,
                      "new_original_body_or_data_read":False,"target_compiled":False,"target_executed":False,
                      "emulation":False,"network":False,"hardware":False,"physical_compatibility_proved":False,
                      "linked_firmware":False,"native_bin":False,"OTA_verified":False},separators=(",",":")))


if __name__=="__main__":main()
