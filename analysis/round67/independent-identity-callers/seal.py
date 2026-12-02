"""One final caller/reference guard. No target or identity-value execution."""
import hashlib
import json
from pathlib import Path

BASE = Path("apk-analysis/tsl9-function-hardware")
OWN = BASE / "sixty-seventh-round/independent-identity-callers"


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def copy_contract(rows):
    return [(r["source_sp_offset"], r["destination_sp_offset"], r["config_offset"]) for r in rows] == [(8+i, 40+i, 24+i) for i in range(6)]


def main():
    final = OWN / "final-audit.json"
    assert not final.exists(), "sealed package; do not rewrite"
    names = {"analyze.py", "caller-evidence.json", "reference-evidence.json", "README.md", "seal.py"}
    assert {p.name for p in OWN.iterdir()} == names
    caller, reference = load(OWN / "caller-evidence.json"), load(OWN / "reference-evidence.json")
    for row in caller["input_guards"]:
        assert identity(row["path"]) == row
    r58 = load(BASE / "fifty-eighth-round/independent-rom-reference/reference-evidence-final.json")
    assert reference["public_header"]["sha256"] == r58["local_header"]["identity"]["sha256"]
    tests = []

    def check(name, condition):
        assert condition, name
        tests.append({"name": name, "passed": True})

    stack = caller["stack"]
    check("same96B frame through syncROM call", stack["frame_bytes"] == 96 and stack["allocated_pc"] == "0x1973c" and stack["released_pc"] == "0x19866")
    check("identity buffer six-byte half-open range", stack["identity_destination_half_open"] == [8, 14])
    check("cfg64B half-open range", stack["config_half_open"] == [16, 80])
    check("ascendingcopy exactsource and destination", copy_contract(stack["copy_iterations"]))
    mutated = [dict(row) for row in stack["copy_iterations"]]
    mutated[0]["destination_sp_offset"] = 39
    check("offbyone destination39 rejected", not copy_contract(mutated))
    mutated = [dict(row) for row in stack["copy_iterations"]]
    for i, row in enumerate(mutated):
        row["source_sp_offset"] = 13-i
    check("alternate publicreverse branch rejected", not copy_contract(mutated))
    check("cfgidentity offset24 through29", stack["config_field_offsets"] == [24, 30])
    check("identity source does not overlapcfg", stack["identity_destination_half_open"][1] <= stack["config_half_open"][0])
    check("cfg does not overlapcallee-saved spill", stack["config_half_open"][1] <= stack["saved_s0_half_open"][0])
    check("source verifier identities unchangedR59R66", caller["HAL_source_and_verifier_R59_R66_identical"])
    check("all four retained HALnative records308B", len(caller["native_receipt_and_ELF_guards"]) == 4 and all(r["HAL_bytes"] == 308 for r in caller["native_receipt_and_ELF_guards"]))
    check("one originalcall19808 only", all(r["original_call_pc"] == "0x19808" and r["identity_target_reference"]["type"] == 17 for r in caller["native_receipt_and_ELF_guards"]))
    checks = caller["unchanged_checks"]
    check("three raw error predicates preserved", len(checks) == 3 and "a0!=0" in checks[0]["condition"] and "length>=4096" in checks[1]["condition"] and "a0==0" in checks[2]["condition"])
    check("identityreturn not treated assuccess", caller["identity_return_check"].startswith("No a0 use after18CAA"))
    check("readeradmission50B14ops only", caller["reader_contract_parent_retained_metadata"]["bytes"] == 50 and caller["reader_contract_parent_retained_metadata"]["ops"] == 14)
    check("actualidentity values neverread", caller["reader_contract_parent_retained_metadata"]["actual_values_read"] is False)
    check("publicMACreaddefault matching candidate", reference["reference_config_candidate"]["MacAddr_half_open"] == [24, 30])
    check("publicheaderboundednegative only", not any(reference["bounded_ASCII_search"].values()))
    check("publicreference notphysicalROMproof", reference["R59_ROM_population_conclusion_reused"]["established"] is False)
    check("no targetcompileexecutehardwareor network", all(reference["execution"][k] is False for k in reference["execution"]))
    result = {"kind": "R67-independent-identity-callers-final-readonly-audit", "sealed": True,
        "phase": "R66-delivered retained caller/reference metadata plus R67admitted code guard; no R67native artifact claim",
        "baseline": caller["baseline"], "input_guards": caller["input_guards"],
        "guarded_inputs": len(caller["input_guards"]), "host_metadata_checks": len(tests), "tests": tests,
        "members_excluding_final": [identity(OWN / name) for name in sorted(names)],
        "non_build_files_including_final": 6, "limits": caller["limits"], "execution": reference["execution"],
        "actual_identity_values_read_or_printed": False, "product_helpers_or_old_seals_modified": False}
    final.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert load(final) == result
    assert {p.name for p in OWN.iterdir()} == names | {"final-audit.json"}
    print(json.dumps({"passed": True, "final": identity(final), "files": 6, "guards": len(caller["input_guards"]), "metadata_checks": len(tests)}))


if __name__ == "__main__":
    main()
