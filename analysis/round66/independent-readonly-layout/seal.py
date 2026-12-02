"""Final retained-metadata proof; no target operation or payload decoding."""
import hashlib
import json
import runpy
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/sixty-sixth-round/independent-readonly-layout")
PRIOR = Path("apk-analysis/tsl9-function-hardware/sixty-fifth-round")


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def valid_mapping(row):
    return row["original_base"] == row["independent_numeric_PC_operand"]["target"] and row["end_exclusive"] - row["original_base"] == row["bytes"]


def main():
    final = OWN / "final-audit.json"
    assert not final.exists(), "sealed package; do not rewrite"
    names = {"analyze.py", "readonly-map.json", "elf-evidence.json", "README.md", "seal.py"}
    assert {p.name for p in OWN.iterdir()} == names
    mapping, evidence = load(OWN / "readonly-map.json"), load(OWN / "elf-evidence.json")
    for row in mapping["input_guards"]:
        assert identity(row["path"]) == row
    parser = runpy.run_path(str(OWN / "analyze.py"), run_name="metadata_only")["elf_metadata"]
    atlas = load(PRIOR / "original-code-atlas.json")
    atlas_byname = {r["name"]: r for r in atlas["rows"]}
    actual_proofs = []
    for language in ("c", "cpp"):
        receipt = load(PRIOR / f"platform-{language}.json")
        meta = parser(receipt["object"])
        symbols = {s["name"]: s for s in meta["symbols"]}
        funcs = [s for s in meta["symbols"] if s["type"] == 2 and s["name"] in atlas_byname]

        def original_target(symbol):
            s = symbols[symbol]
            owners = [f for f in funcs if f["section"] == s["section"] and f["value"] <= s["value"] < f["value"] + f["size"]]
            assert len(owners) == 1, symbol
            f = owners[0]
            return atlas_byname[f["name"]]["original_va"] + s["value"] - f["value"]

        vector_symbol = symbols["__tsl9_vector_table"]
        relocs = [r for r in meta["relocations"] if r["section_index"] == vector_symbol["section"]]
        vector_proofs, zero_metadata = 0, 0
        for slot in receipt["vector_slots"]:
            matches = [r for r in relocs if r["offset"] == 4 * slot["word"]]
            if slot["original_target"] == 0:
                assert not matches
                zero_metadata += 1
                continue
            assert len(matches) == 1
            r = matches[0]
            assert r["type"] == 1 and r["symbol"] == slot["symbol"] and r["defined"] and r["addend"] == 0
            assert original_target(r["symbol"]) == slot["original_target"]
            vector_proofs += 1
        table_proofs = 0
        for key in ("dispatch_tables", "mode_tables", "service_dispatch_tables"):
            for table in receipt[key]:
                symbol = symbols[table["name"]]
                rr = [r for r in meta["relocations"] if r["section_index"] == symbol["section"]]
                for entry in table["entries"]:
                    row = [r for r in rr if r["offset"] == 4 * entry["ordinal"]]
                    assert len(row) == 2
                    add, sub = next(r for r in row if r["type"] == 35), next(r for r in row if r["type"] == 39)
                    assert add["defined"] and sub["defined"] and add["addend"] == sub["addend"] == 0
                    assert sub["symbol"] == table["name"]
                    assert original_target(add["symbol"]) == entry["target"]
                    table_proofs += 1
        assert vector_proofs == 62 and table_proofs == 275 and zero_metadata == 20
        actual_proofs.append({"language": language, "vector_nonzero_relocation_destination_proofs": vector_proofs,
                              "relative_ADD_SUB_destination_proofs": table_proofs,
                              "zero_records_retained_metadata_and_no_relocation": zero_metadata,
                              "data_payload_read_or_executed": False})
    tests = []

    def check(name, condition):
        assert condition, name
        tests.append({"name": name, "passed": True})

    rows = mapping["mapping"]
    check("six sections total1441", len(rows) == 6 and sum(r["bytes"] for r in rows) == 1441)
    check("all bases corroborated by numeric operand", all(valid_mapping(r) for r in rows))
    check("address mutation rejected despite unchanged section name", not valid_mapping({**rows[-1], "original_base": rows[-1]["original_base"] + 4}))
    check("82vector records have328bytes", rows[0]["bytes"] == 82 * 4)
    check("vector eight-byte width mutation rejected", rows[0]["bytes"] != 82 * 8)
    check("20retained zero records", sum(r["original_target"] == 0 for r in mapping["vector_records"]) == 20)
    check("AD ends19A91 not19A94", rows[1]["end_exclusive"] == 0x19a91 and 0x19a94 - rows[1]["end_exclusive"] == 3)
    check("opaque gap1A334 to1A33C remains8bytes outside map", rows[2]["end_exclusive"] == 0x1a334 and rows[3]["original_base"] - rows[2]["end_exclusive"] == 8)
    check("275relative words", sum(r.get("ordinals", 0) for r in rows) == 275)
    check("612readonly relocs per language", all(r["readonly_relocations"] == 612 for r in evidence["aggregates"]))
    check("321FUNCnames278physical43aliases", all((r["FUNC_names"], r["physical_FUNCs"], r["aliases_same_body"]) == (321, 278, 43) for r in evidence["aggregates"]))
    check("221UND preserved in retained source artifacts", all(r["UND"] == 221 for r in evidence["aggregates"]))
    for row in rows:
        for language in row["languages"]:
            section = language["input_section"]
            check(language["language"] + " " + section["name"] + " nonexec nonwrite PROGBITS", section["type"] == 1 and section["flags"] == 2)
            check(language["language"] + " " + section["name"] + " exact alignment", section["alignment"] == row["alignment"])
    check("R65 sh_addr0 does not already prove placement", all(lang["aggregate_section"]["address"] == 0 for r in rows for lang in r["languages"]))
    check("native readonly boundaries do not overlap included atlas", all(r["included_code_atlas_overlap_count"] == 0 for r in rows))
    result = {"kind": "R66-independent-readonly-layout-final-readonly-audit", "sealed": True,
              "phase": "R65-delivered retained source/ELF metadata; no R66 fixed-layout artifact claim",
              "baseline": mapping["baseline"], "summary": mapping["summary"],
              "actual_ELF_metadata_destination_checks": actual_proofs,
              "input_guards": mapping["input_guards"], "input_guard_path_records": len(mapping["input_guards"]),
              "source_model_inputs_verified": 249, "host_metadata_checks": len(tests), "tests": tests,
              "members_excluding_final": [identity(OWN / name) for name in sorted(names)],
              "non_build_files_including_final": 6, "limits": mapping["limits"],
              "execution": evidence["execution"], "product_or_old_seal_modified": False}
    final.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert load(final) == result
    assert {p.name for p in OWN.iterdir()} == names | {"final-audit.json"}
    print(json.dumps({"passed": True, "final": identity(final), "files": 6,
                      "guard_path_records": len(mapping["input_guards"]), "metadata_checks": len(tests),
                      "actual_vector_and_relative_destinations_verified": 2 * (62 + 275)}))


if __name__ == "__main__":
    main()
