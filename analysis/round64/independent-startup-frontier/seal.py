"""One read-only input audit and one final receipt; no target operation."""
import hashlib
import json
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/sixty-fourth-round/independent-startup-frontier")
BASE = Path("apk-analysis/tsl9-function-hardware")


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def require_clock_reference(row):
    return row["owner_source"] == "target_reset.c" and row["symbol"] == "sc_native_init" and row["type"] == 19 and row["offset"] == 120


def main():
    final = OWN / "final-audit.json"
    assert not final.exists(), "sealed package: do not rewrite"
    expected = {"analyze.py", "dependency-evidence.json", "startup-frontier.json", "README.md", "seal.py"}
    assert {p.name for p in OWN.iterdir()} == expected
    inventory, frontier = load(OWN / "dependency-evidence.json"), load(OWN / "startup-frontier.json")
    guards = frontier["input_guards"]
    for row in guards:
        assert identity(row["path"]) == row
    references = [identity(BASE / relative) for relative in
                  ("fifty-eighth-round/README.md", "thirtieth-round/README.md", "sixty-third-round/README.md")]
    summary = inventory["summary"]
    assert summary["UND"] == len(inventory["symbols"]) == 222
    assert sum(summary["roles"].values()) == 222
    assert summary["UND_native_relocations"] == 495 and summary["unmapped_original_sites"] == 0
    tests = []

    def check(name, value):
        assert value, name
        tests.append({"name": name, "passed": True})

    init = frontier["ordered_init_edges"]
    check("fifteen actual definitions despite unported name prefixes", len(init) == 15 and all(r["defined_in_actual_C_ELF"] for r in init))
    mutated = [dict(r) for r in init]
    mutated[5]["defined_in_actual_C_ELF"] = False
    check("one missing definition rejected", not all(r["defined_in_actual_C_ELF"] for r in mutated))
    check("last transfer rd0 tail with RA/SP restored", init[-1]["pc"] == "0x926a" and init[-1]["transfer"] == "rd0-tail-after-RA-SP-restore")
    symbols = {r["symbol"]: r for r in inventory["symbols"]}
    check("address-only AEEC not promoted to a direct edge", symbols["tsl9_runtime_unported_aeec"]["direct_sites"] == 0)
    check("1051C remains opaque address carrier", symbols["tsl9_dispatch_reference_1051c"]["role"] == "opaque-address-only")
    check("15378 no longer unresolved", "tsl9_runtime_unported_15378" not in symbols)
    check("protected body 18CAA retained as init potential path", symbols["tsl9_runtime_unported_18caa"]["potential_direct_paths"]["ordered_init"] == ["0x922e", "0x8e82", "0x19736", "0x18caa"])
    check("13B5C not mislabeled mandatory init", symbols["tsl9_runtime_unported_13b5c"]["potential_direct_paths"]["ordered_init"] is None)
    for clock in frontier["legacy_clock"]["languages"]:
        row = clock["cross_component_references"][0]
        check(clock["language"] + " exact actual reset-clock metadata", require_clock_reference(row))
        check(clock["language"] + " mutation JAL19 to17 rejected", not require_clock_reference({**row, "type": 17}))
        check(clock["language"] + " ten FUNCs and twelve-byte backend", len(clock["functions"]) == 10 and clock["native_backend"]["size"] == 12)
        check(clock["language"] + " frame48 differs from body82", frontier["legacy_clock"]["source_shim_frame_bytes"] == 48 and next(f["size"] for f in clock["functions"] if f["name"] == "sc_native_init") == 82)
    members = [identity(OWN / name) for name in sorted(expected)]
    result = {"kind": "R64-independent-startup-frontier-final-readonly-audit", "sealed": True,
              "phase": "R63-delivered retained native metadata; no R64 destination claim",
              "baseline": frontier["baseline"], "summary": summary,
              "guarded_input_count": len(guards), "input_guards": guards,
              "additional_retained_report_guards": references,
              "host_metadata_checks": len(tests), "tests": tests,
              "members_excluding_final_receipt": members, "non_build_file_count_including_final": 6,
              "execution": {"raw_original_or_canonical_read": False, "target_compile": False,
                            "target_execute_emulate": False, "hardware": False, "network": False,
                            "product_or_old_seal_modified": False},
              "limitations": inventory["limits"]}
    final.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert load(final) == result
    assert {p.name for p in OWN.iterdir()} == expected | {"final-audit.json"}
    print(json.dumps({"final": identity(final), "files": 6, "guards": len(guards),
                      "additional_report_guards": len(references), "metadata_checks": len(tests), "passed": True}))


if __name__ == "__main__":
    main()
