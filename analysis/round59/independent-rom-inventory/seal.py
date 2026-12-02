"""Seal this reference-only package once; no target reads or execution."""
import hashlib
import json
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/fifty-ninth-round/independent-rom-inventory")


def digest(p):
    b = p.read_bytes()
    return {"path": p.as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


final = OWN / "final-audit.json"
assert not final.exists(), "sealed evidence must not be rewritten"
e = load(OWN / "inventory-evidence.json")
for expected in e["inputs"]:
    assert digest(Path(expected["path"])) == expected
assert e["actual_retained_selected_bytes"]["unique_addressed_bytes"] == 966
assert e["actual_retained_selected_bytes"]["sum_with_repetition"] == 990
assert e["full_source_metadata_only"]["prior_span_metadata_byte_sum"] == 190864
assert e["actual_retained_selected_bytes"]["overlap_mismatches"] == []
assert e["reset_first_instruction"]["destination_hex"] == "0x6dd04"
assert not e["reset_first_instruction"]["destination_first_4_bytes_retained"]
assert e["host_decoder_sanity"]["cases"] == 3 and e["host_decoder_sanity"]["failed"] == 0
assert not e["RAMJT_population_conclusion"]["established"]
manifest = Path("C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json")
mi = digest(manifest)
assert mi["sha256"] == "f34d813aca3ef6226fca87542d2b46dffae5534c829179e9da123872c7e3fa45"
m = load(manifest)
assert m["round"] == 58 and len(m["files"]) == 325 and m["source_model_inputs"] == 228
files = [digest(p) for p in sorted(OWN.iterdir()) if p.is_file() and p != final]
result = {"kind": "R59-independent-public-ROM-inventory-final-audit", "status": "PASS",
          "phase": "R59-investigation; actual-current-product-sealed-R58",
          "product_metadata_only": {"manifest": mi, "members": 325, "model_inputs": 228,
                                    "product_member_fullhash_performed": False},
          "reference_identity_guards": len(e["inputs"]),
          "retained_public_byte_unique_count": 966,
          "retained_byte_classification": "Selected code/data prefixes, pointer words, reset word and version text; not full executable ROM.",
          "public_reset_JAL_destination": "0x6dd04", "destination_code_retained": False,
          "host_decoder_sanity": e["host_decoder_sanity"],
          "RAMJT_population_established": False,
          "negative_scope": "Bounded filename search with explicit excluded/duplicate trees; archive members and other disks not inventoried.",
          "network": False, "target_content_reads": False, "target_execution_emulation": False,
          "target_compilation": False, "hardware": False,
          "files_excluding_final": files, "non_generated_files_including_final": len(files)+1,
          "sealed": True}
final.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
assert load(final) == result
print(json.dumps({"final_audit": digest(final), "non_generated_files": len(files)+1,
                  "reference_inputs": len(e["inputs"]), "sanity_cases": 3}))
