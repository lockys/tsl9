"""One bounded final identity guard and seal; never runs target code."""
import hashlib
import json
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/fifty-eighth-round/independent-rom-reference")
PRODUCT = Path("C:/Users/locky/Documents/projects/re-tsl9")
EXPECTED_MANIFEST = "f62bb982ff840bfeb212910ce1dcf40ddc482df941ec219a67844cc0c0b55c45"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ident(p):
    b = p.read_bytes()
    return {"path": p.as_posix(), "bytes": len(b), "sha256": sha(b)}


def read_json(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


final = OWN / "final-audit.json"
assert not final.exists(), "sealed evidence must not be rewritten"
evidence = read_json(OWN / "reference-evidence-final.json")
reference_checks = []
for row in evidence["inputs"]:
    actual = ident(Path(row["path"]))
    assert actual == row, ("public reference drift", row["path"])
    reference_checks.append(actual)
sources = {s["url"].rsplit("/", 1)[-1]: s for s in evidence["official_examples"]["sources"]}
mcu = {r["line"]: r["text"] for r in sources["MCU.c"]["selected_lines"]}
assert mcu[84] == "void WCHBLE_Init(void)"
assert "g_LLE_IRQLibHandlerLocation = (uint32_t)LLE_IRQLibHandler" in mcu[89]
assert "tmos_memcmp" in mcu[91] and "tmos_memset" in mcu[102]
assert "MEMAddr" in mcu[103] and "MEMLen" in mcu[104]
assert "MEMLen < 4 * 1024" in mcu[147]
assert "BLE_LibInit(&cfg)" in mcu[151]
assert "CRC" in mcu[157] and "BB_IRQn" in mcu[158] and "LLE_IRQn" in mcu[159]
sched = {r["line"]: r["text"] for r in sources["ble_task_scheduler.S"]["selected_lines"]}
assert sched[5] == ".extern g_LLE_IRQLibHandlerLocation"
assert "la a1, g_LLE_IRQLibHandlerLocation" in sched[90]
assert "lw a0, 0(a1)" in sched[91] and "jalr x1, 0(a0)" in sched[92]
assert evidence["lle_declaration_search"]["local_v140_header_name_hits"] == []
cfg = evidence["v130_config_reference"][0]["lines"]
assert any("uint32_t MEMAddr;" in line for line in cfg)
assert any("uint16_t MEMLen;" in line for line in cfg)
manifest_path = PRODUCT / "export-manifest.json"
manifest_identity = ident(manifest_path)
assert manifest_identity["sha256"] == EXPECTED_MANIFEST, "current product phase changed"
manifest = read_json(manifest_path)
assert manifest["round"] == 57 and manifest["source_model_inputs"] == 225
assert len(manifest["files"]) == 319
members = []
target_metadata_only = []
for row in manifest["files"]:
    relative = Path(row["file"])
    assert not relative.is_absolute() and ".." not in relative.parts
    p = PRODUCT / relative
    if relative.suffix.lower() in (".bin", ".hex", ".apk", ".zip"):
        assert p.is_file() and p.stat().st_size == row["bytes"]
        target_metadata_only.append({"file": relative.as_posix(), "bytes": row["bytes"],
            "declared_manifest_sha256": row["sha256"], "exists_and_size_verified": True,
            "content_hash_verified_this_run": False})
        continue
    actual = ident(p)
    assert actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"], row["file"]
    members.append({"file": relative.as_posix(), "bytes": actual["bytes"], "sha256": actual["sha256"]})
own_rows = [ident(p) for p in sorted(OWN.iterdir()) if p.is_file() and p != final]
result = {"kind": "R58-independent-public-reference-final-audit", "status": "PASS",
          "phase": "R58-staged-native-before-product-copy; actual-current-product-R57",
          "scope": "existing public-reference fragments and filename metadata only; original pointer-writer observation belongs to parent",
          "product": {"manifest": manifest_identity, "round": 57, "members": 319,
              "model_inputs": 225, "hash_verified_non_target_members": len(members),
              "all_non_target_member_size_sha_match": True,
              "target_members_metadata_only": target_metadata_only,
              "member_metadata_digest": sha(json.dumps(members, sort_keys=True, separators=(",", ":")).encode()),
              "root_verification_identity": ident(PRODUCT / "verification-local.json")},
          "reference_inputs": reference_checks, "local_public_contract_assertions": "PASS",
          "inventory": {"filenames": evidence["inventory"]["total_filename_count"],
              "native_suffix_counts": evidence["inventory"]["suffix_counts"],
              "raw_public_native_candidates": evidence["inventory"]["raw_public_native_candidates"],
              "archive_members_read": False},
          "execution": {"network": False, "target_compile": False, "target_execute": False,
              "target_emulate": False, "new_original_body_read": False, "hardware": False},
          "limits": ["Public library ABI/version is not physical device proof.",
              "Declared source raw SHA values are prior retrieval metadata, distinct from local JSON container hashes.",
              "No SDK archive or ROM table contents read; no provider pointer value inferred.",
              "R58 native and original writer proofs are separate parent evidence, not this package's producer."],
          "files_excluding_final": own_rows, "non_generated_files_including_final": len(own_rows) + 1,
          "sealed": True}
final.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
readback = read_json(final)
assert readback == result
print(json.dumps({"final_audit": ident(final),
                  "non_generated_files": result["non_generated_files_including_final"],
                  "reference_inputs": len(reference_checks), "non_target_members_hash_verified": len(members),
                  "target_members_metadata_only": len(target_metadata_only),
                  "phase": result["phase"]}))
