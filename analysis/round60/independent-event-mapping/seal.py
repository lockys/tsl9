"""One read-only source/artifact/manifest guard and final seal."""
import hashlib
import json
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/sixtieth-round/independent-event-mapping")


def identity(p):
    b = p.read_bytes()
    return {"path": p.as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


final = OWN / "final-audit.json"
assert not final.exists(), "sealed package must not be rewritten"
e = load(OWN / "mapping-evidence.json")
guards = e["inputs"] + [r["identity"] for r in e["source_identities"]]
for elf in e["ELF_metadata"]:
    guards += [elf["receipt"], elf["elf"]]
for expected in guards:
    assert identity(Path(expected["path"])) == expected
assert e["instruction_count"] == 915 and e["byte_extent"] == 2884
assert e["pair_count"] == 46 and e["unique_numeric_targets"] == 32
assert len(e["ram_mapping"]) == 14 and len(e["new_unique_opaque_references"]) == 18
for r in e["ram_mapping"]:
    assert int(r["target"],0) - int(r["base"],0) == r["addend"]
    assert r["origin_evidence"]["addend"] == 0 and r["origin_evidence"]["anchor_verified"]
for target in ("0x17dfa", "0x10d2e", "0x10bdc", "0x10cfe", "0x8386"):
    row = next(r for r in e["direct_mapping"] if r["target"] == target)
    assert row["existing_native_body_ledger"] == []
    for elf in e["ELF_metadata"]:
        assert elf["suffix_symbol_matches"][target] == []
manifest = Path("C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json")
mi = identity(manifest)
assert mi["sha256"] == "764c53a16d465a9b7ca746f5482be7df393d1649374ff4c106b57e0525af0f68"
m = load(manifest)
assert m["round"] == 59
files = [identity(p) for p in sorted(OWN.iterdir()) if p.is_file() and p != final]
out = {"kind": "R60-independent-event-mapping-final-audit", "status": "PASS",
       "phase": "R60 investigation; actual-current-product-sealed-R59",
       "current_product_metadata_only": {"manifest": mi, "round": 59, "members": len(m["files"]),
           "source_model_inputs": m["source_model_inputs"], "full_product_hash_performed": False},
       "input_source_ELF_identity_guards": len(guards),
       "scope": {"start": "0x11844", "end_exclusive": "0x12388", "instructions": 915,
           "bytes_extent_metadata": 2884, "pairs": 46, "direct_edges": 15, "direct_targets": 8,
           "RAM_unique_targets_reused": 14, "new_flash_opaque_references": 17, "new_other_opaque_address_operands": 1},
       "alias_requirements": {"new_private_same_body_aliases": ["tsl9_service_events_dispatch_111d2", "tsl9_service_events_scan_10c48"],
           "reuse_existing": "tsl9_internal_scheduler_register_9102", "unread_direct_targets_und": 5},
       "no_new_original_bytes_or_data": True, "new_original_callee_body_reads": False,
       "native_compilation": False, "target_execution_emulation": False, "network": False, "hardware": False,
       "files_excluding_final": files, "non_generated_files_including_final": len(files)+1, "sealed": True}
final.write_text(json.dumps(out, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
assert load(final) == out
print(json.dumps({"final_audit": identity(final), "non_generated_files": len(files)+1,
                  "identity_guards": len(guards), "product_round": 59, "product_members": len(m["files"])}))
