"""One final alias/prefix metadata audit, never an activation generator."""
import hashlib
import json
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/sixty-eighth-round/independent-init-check-linkage")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(data), "sha256": digest(data)}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main():
    final = OWN / "final-audit.json"
    assert not final.exists(), "sealed package; do not rewrite"
    names = {"analyze.py", "linkage-evidence.json", "guard-transition.json", "README.md", "seal.py"}
    assert {p.name for p in OWN.iterdir()} == names
    linkage, guard = load(OWN / "linkage-evidence.json"), load(OWN / "guard-transition.json")
    for row in linkage["input_guards"]:
        assert identity(row["path"]) == row
    source = Path(guard["source"]["path"]).read_bytes()
    suffix = guard["minimal_append_text"].encode("ascii")
    combined = source + suffix
    tests = []

    def check(name, value):
        assert value, name
        tests.append({"name": name, "passed": True})

    check("completeR67prefix17664 retained", len(source) == 17664 and digest(combined[:17664]) == guard["source"]["sha256"])
    bad = bytearray(combined)
    bad[17000] ^= 1
    check("mutation in existing684 suffix rejected byfullprefix guard", digest(bad[:17664]) != guard["source"]["sha256"])
    bad = bytearray(combined)
    bad[20] ^= 1
    check("mutation in original16980 prefix rejected", digest(bad[:16980]) != guard["existing_frozen_record"]["legacy_sha256"])
    update = guard["record_update_obligations"]
    check("original frozenprefix remains16980", update["frozen_prefix_bytes"] == 16980)
    check("entire current suffix hash includes old684", digest(combined[16980:]) == update["appended_sha256_example_entire_suffix"])
    check("newchunk hash alone cannot replace entiresuffix", digest(suffix) != update["appended_sha256_example_entire_suffix"])
    check("appendedcontainer count remains6", update["appended_containers_stay"] == len(guard["all_six_existing_container_guards"]) == 6)
    check("unchanged47 andpreserved53 remain", update["unchanged_frozen_sources_stay"] == 47 and update["preserved_frozen_sources_stay"] == 53)
    check("single alias declaration only", guard["minimal_append_text"].count("extern void tsl9_internal_config_read_9d9e(void)") == 1)
    check("alias target stableprivateasm name", 'alias("tsl9_config_read_9d9e")' in guard["minimal_append_text"])
    check("stronghidden alias no weak attribute", 'visibility("hidden")' in guard["minimal_append_text"] and "weak" not in guard["minimal_append_text"])
    check("no duplicatefunction body in append", "__asm__" not in guard["minimal_append_text"] and "TSL9_NATIVE" not in guard["minimal_append_text"])
    check("reader34B two-word register result", linkage["config_read_contract"]["bytes"] == 34 and linkage["config_read_contract"]["return"]["a1"] == "LW current_sp+4")
    check("ROM count8 still raw", linkage["config_read_contract"]["call_operands"]["a2"] == 8 and "not proof" in linkage["config_read_contract"]["provider_limit"])
    check("caller needs no source change", linkage["caller_9E2C"]["source_changes_required"] is False)
    check("935C linkage original9E5C JAL17", all(r["935C_reference"]["type"] == 17 and r["935C_reference"]["offset"] == 48 for r in linkage["native_evidence"]))
    check("new alias absent fromold and expected samebody", all(r["alias_not_yet_present"] and r["strong_hidden_alias_expected"]["size"] == 34 and r["strong_hidden_alias_expected"]["additional_code_bytes"] == 0 for r in linkage["native_evidence"]))
    check("four code scopes exact216B87ops", sum(r["bytes"] for r in linkage["admitted_code_guards"]) == 216 and sum(r["ops"] for r in linkage["admitted_code_guards"]) == 87)
    op = {r["addr"]: r["opcode"] for r in linkage["935C_comparison_operands"]}
    check("raw sub-seqz-store retained", op[0x9374] == "sub a0, s0, a0" and op[0x937c] == "seqz a0, a0" and op[0x9380] == "sb a0, 175(gp)")
    check("constanttrue sequence rejected", op[0x937c] != "li a0, 1")
    predicate = linkage["935C_raw_predicate"]
    check("full32 RHS not silently truncated", "FULL32" in predicate["rhs"] and "s0_after9312" in predicate["formula"])
    check("different GP flag bytes", predicate["GP175_and_GP177_are_different_bytes"])
    check("no originaldataexecutionnetworkor generator", all(value is False for value in linkage["execution"].values()))
    result = {"kind": "R68-independent-init-check-linkage-final-readonly-audit", "sealed": True,
        "phase": "R67-delivered source/ELF and R68capture metadata; proposed alias, no R68native artifact claim",
        "baseline": linkage["baseline"], "input_guards": linkage["input_guards"], "guarded_inputs": len(linkage["input_guards"]),
        "members_excluding_final": [identity(OWN / name) for name in sorted(names)], "non_build_files_including_final": 6,
        "host_metadata_checks": len(tests), "tests": tests, "execution": linkage["execution"],
        "limits": linkage["scope_limits"] + guard["limits"], "product_helpers_or_old_seals_modified": False}
    final.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert load(final) == result
    assert {p.name for p in OWN.iterdir()} == names | {"final-audit.json"}
    print(json.dumps({"passed": True, "final": identity(final), "files": 6,
                      "guards": len(linkage["input_guards"]), "metadata_checks": len(tests)}))


if __name__ == "__main__":
    main()
