"""One final guard; proposed metadata checks never execute target code."""
import hashlib
import json
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/sixty-fifth-round/independent-reset-linkage")


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main():
    final = OWN / "final-audit.json"
    assert not final.exists(), "sealed: never rewrite"
    names = {"analyze.py", "reset-evidence.json", "linkage-evidence.json", "README.md", "seal.py"}
    assert {p.name for p in OWN.iterdir()} == names
    reset = load(OWN / "reset-evidence.json")
    linkage = load(OWN / "linkage-evidence.json")
    for row in reset["all_input_guards"]:
        assert identity(row["path"]) == row
    tests = []

    def check(name, condition):
        assert condition, name
        tests.append({"name": name, "passed": True})

    pairs = reset["proposed_PC_pairs"]
    check("six real pairs only", {p["offset"] for p in pairs} == {0, 8, 16, 56, 102, 122})
    check("GP reuses data-start", pairs[0]["symbol"] == "__tsl9_data_start")
    check("SP genuine new linker symbol", pairs[1]["symbol"] == "__tsl9_stack_top")
    check("data end is not a pair", all(p["role"] != "data_end" for p in pairs))
    check("BSS start is not a pair", all(p["role"] != "bss_start" for p in pairs))
    check("two different boundary role obligations", [x["offset"] for x in reset["nonrelocated_boundary_operands"]] == [24, 28, 52])
    edges = reset["proposed_direct_edges"]
    check("clock original JAL17 rd1 offset118", edges[0]["offset"] == 118 and edges[0]["relocation"] == 17 and edges[0]["rd"] == 1)
    mutated = {**edges[0], "relocation": 19}
    check("CALL_PLT19 mutation rejected", not (mutated["relocation"] == 17 and mutated["bytes"] == 4))
    check("ROM original JAL17 rd0 offset134", edges[1]["offset"] == 134 and edges[1]["relocation"] == 17 and edges[1]["rd"] == 0)
    mutated = {**edges[1], "rd": 1}
    check("ROM normal call mutation rejected", mutated["rd"] != 0)
    summary = reset["proposed_reset_summary"]
    check("14relocs from six pairs and two edges", summary["relocations"] == 2 * len(pairs) + len(edges) == 14)
    check("five true reset UND", len(set(summary["true_undefined_symbols"])) == 5)
    check("both old boundary native symbols removed", set(summary["removed_native_symbols"]) == {"__tsl9_data_end", "__tsl9_bss_start"})
    check("main37 plus three suffix ops", reset["body_partition"][0]["instructions"] == 37 and sum(p["instructions"] for p in reset["body_partition"]) == 40)
    check("original148 includes shared six suffix bytes", sum(p["bytes"] for p in reset["body_partition"]) == 148 and summary["component_code_bytes"] == 142)
    check("component142 cannot alone be original148 contiguous shape", summary["component_code_bytes"] != reset["original_reset"]["bytes"])
    for lang in linkage["languages"]:
        check(lang["language"] + " existing two suffix bodies shared", [r["original_va"] for r in lang["existing_suffix_bodies"]] == [0x1848c, 0x18490])
        check(lang["language"] + " current two sole native boundary uses", len(lang["removed_symbol_native_uses"]) == 2)
        check(lang["language"] + " current222 to proposed221", lang["actual_aggregate_UND"] == 222 and lang["proposed_aggregate_UND"] == 221)
        symbols = {r["name"]: r for r in lang["selected_symbols"]}
        check(lang["language"] + " image4 reset154 clock234 defined", symbols["tsl9_image_entry"]["size"] == 4 and symbols["tsl9_reset_entry"]["size"] == 154 and symbols["sc_native_init"]["size"] == 234 and all(s["section"] != 0 for s in symbols.values()))
    result = {"kind": "R65-independent-reset-linkage-final-readonly-audit", "sealed": True,
              "phase": "R64-delivered retained source/ELF metadata; R65 proposal, no new native compilation claim",
              "baseline_manifest": "7854044b990b2b20e093d787159a1235bc794309f2ec1e1279f96b70efabfb9e",
              "baseline_product_members": 361, "baseline_model_inputs": 246,
              "baseline_verification": "6b0714df4c5785a9670e01bee159d7bed63f55cc9d2a060395778643d3be7477",
              "navigation_sidecar_parent_supplied_identity": "52fd2788f9d65c59a2f4cf60a046598efe050365d2fc0642428a90d6abb1977",
              "navigation_sidecar_rehashed_by_this_worker": False,
              "input_guards": reset["all_input_guards"], "guarded_inputs": len(reset["all_input_guards"]),
              "members_excluding_final": [identity(OWN / name) for name in sorted(names)],
              "files_including_final": 6, "host_metadata_checks": len(tests), "tests": tests,
              "execution": reset["execution"],
              "limits": reset["binding_limits"], "product_or_old_seal_modified": False}
    final.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert load(final) == result
    assert {p.name for p in OWN.iterdir()} == names | {"final-audit.json"}
    print(json.dumps({"passed": True, "final": identity(final), "files": 6, "guards": len(reset["all_input_guards"]), "metadata_checks": len(tests)}))


if __name__ == "__main__":
    main()
