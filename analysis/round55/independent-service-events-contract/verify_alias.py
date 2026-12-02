"""Compile only: missing/present1950C alias and all15 old-body preservation."""
import argparse
import json
import sys
from pathlib import Path
from elf_service_events import HERE, body, own_relocs, parse, sha
from verify_native import build

ALIAS = "tsl9_internal_rtc_select_1950c"
TARGET = "tsl9_rtc_startup_1950c"


def relocation_signature(e, name):
    return [(r["relative_offset"], r["type"], r["symbol"]["name"], r["addend"])
            for r in own_relocs(e, name)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpp", action="store_true")
    ap.add_argument("--red", action="store_true")
    a = ap.parse_args()
    mode, phase = ("cpp" if a.cpp else "c"), ("red" if a.red else "green")
    src = HERE/("alias-red-input" if a.red else "green-input")/"src/target_ble_services.c"
    receipt = HERE/"parent-receipts"/("alias-"+phase+"-"+mode+".json")
    old_receipt = HERE.parent.parent/"fifty-fourth-round"/("platform-stage-"+mode+".json")
    original = json.loads(old_receipt.read_text())
    old_part = next(c for c in original["components"] if Path(c["object"]).name.startswith("target_ble_services-"))
    old_object = Path(old_part["object"])
    assert sha(old_object) == old_part["object_sha256"]
    before = {str(p): sha(p) for p in [old_receipt, old_object, receipt, Path(__file__)]}
    obj, audit = build(src, a.cpp, "alias-"+phase+"-"+mode)
    expected = json.loads(receipt.read_text())
    assert sha(obj) == expected["object_sha256"]
    new_component = parse(Path(audit["components"][0]["object"]))
    old = parse(old_object)
    old_fns = {n:q for n,q in old["symbols"].items() if q["section"] and q["type"] == 2 and q["bytes"]}
    assert len(old_fns) == 15
    proofs = []
    for n,q in old_fns.items():
        nq = new_component["symbols"][n]
        assert (nq["bytes"], nq["type"], nq["bind"], nq["visibility"]) == (q["bytes"], q["type"], q["bind"], q["visibility"])
        assert body(new_component,n) == body(old,n)
        assert relocation_signature(new_component,n) == relocation_signature(old,n)
        proofs.append({"symbol": n, "bytes": q["bytes"], "old_body_exact_bytes": True,
                       "all_relocation_offsets_types_names_addends_preserved": True,
                       "deep_original_body_analysis": False})
    e = parse(obj)
    present = ALIAS in e["symbols"]
    assert present != a.red
    alias = None
    if present:
        x,y = e["symbols"][ALIAS],e["symbols"][TARGET]
        assert x["bind"] == 1 and x["type"] == 2 and x["visibility"] == 2
        assert (x["section"],x["value"],x["bytes"]) == (y["section"],y["value"],y["bytes"])
        assert x["bytes"] == 6
        alias = {"name": ALIAS, "target": TARGET, "bytes": 6,
                 "strong_GLOBAL_FUNC_HIDDEN": True, "same_section_value_size": True}
    assert not e["writable"]
    assert before == {str(p): sha(Path(p)) for p in before}
    print(json.dumps({"schema": "r55-independent1950c-alias-native-v1", "pass": not a.red,
                      "expected_missing_alias_RED": a.red, "mode": mode, **audit,
                      "parent_object_SHA_exact_match": True, "extra_guards": before,
                      "old_physical_bodies": 15, "old_body_proofs": proofs,
                      "new_alias": alias, "missing_aliases": [ALIAS] if a.red else [],
                      "new_code_body_allocated": False, "data_contents_read": False,
                      "target_executed": False, "emulation": False, "network": False, "hardware": False}, separators=(",", ":")))
    sys.exit(1 if a.red else 0)


if __name__ == "__main__":
    main()
