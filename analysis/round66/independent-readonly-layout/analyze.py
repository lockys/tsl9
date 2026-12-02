"""R66 retained metadata only. Never reads original firmware or section payloads."""
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

BASE = Path("apk-analysis/tsl9-function-hardware")
PRIOR = BASE / "sixty-fifth-round"
OWN = BASE / "sixty-sixth-round/independent-readonly-layout"
GUARDS = {}


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    row = {"path": path.as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    GUARDS[row["path"]] = row
    return row


def load(path):
    identity(path)
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def elf_metadata(path):
    """Headers, symbols, strings, relocs; no executable/data section decoding."""
    identity(path)
    data = Path(path).read_bytes()
    h = struct.unpack_from("<16sHHIIIIIHHHHHH", data)
    assert h[0][:6] == b"\x7fELF\x01\x01" and h[1:3] == (1, 243)
    raw = [struct.unpack_from("<IIIIIIIIII", data, h[6] + i * h[11]) for i in range(h[12])]
    n = raw[h[13]]
    names = data[n[4]:n[4] + n[5]]

    def string(table, offset):
        return table[offset:table.find(b"\0", offset)].decode("ascii")

    sections = [{"index": i, "name": string(names, s[0]), "type": s[1], "flags": s[2], "address": s[3],
                 "offset": s[4], "bytes": s[5], "link": s[6], "info": s[7], "alignment": s[8], "entsize": s[9]}
                for i, s in enumerate(raw)]
    symbols, tables = [], {}
    for index, s in enumerate(raw):
        if s[1] != 2:
            continue
        strings_section = raw[s[6]]
        strings = data[strings_section[4]:strings_section[4] + strings_section[5]]
        entries = []
        for offset in range(s[4], s[4] + s[5], s[9]):
            name, value, size, info, other, section = struct.unpack_from("<IIIBBH", data, offset)
            row = {"name": string(strings, name), "value": value, "size": size, "binding": info >> 4,
                   "type": info & 15, "visibility": other & 3, "section": section}
            entries.append(row)
            if row["name"]:
                symbols.append(row)
        tables[index] = entries
    relocs = []
    for s in sections:
        if s["type"] not in (4, 9):
            continue
        for offset in range(s["offset"], s["offset"] + s["bytes"], s["entsize"]):
            place, info = struct.unpack_from("<II", data, offset)
            sym = tables[s["link"]][info >> 8]
            relocs.append({"section": sections[s["info"]]["name"], "section_index": s["info"], "offset": place,
                           "type": info & 255, "symbol": sym["name"], "defined": sym["section"] != 0,
                           "addend": struct.unpack_from("<i", data, offset + 8)[0] if s["type"] == 4 else None})
    return {"sections": sections, "symbols": symbols, "relocations": relocs,
            "file_symbols": [s["name"] for s in symbols if s["type"] == 4]}


def readonly_sections(meta):
    return [s for s in meta["sections"] if s["type"] == 1 and s["flags"] & 2 and not s["flags"] & 5 and s["bytes"]]


def audit():
    manifest_path = PRIOR / "model-root/export-manifest.json"
    manifest = load(manifest_path)
    assert identity(manifest_path)["sha256"] == "5de9d7a75fd8d18293eaff79809d02842aa0cf3a669ba507a48a2937abc7bdba"
    assert manifest["round"] == 65 and len(manifest["files"]) == 367 and manifest["source_model_inputs"] == 249
    root = manifest_path.parent
    source_guards = []
    for row in manifest["files"]:
        if not row["file"].startswith("experiments/tsl9-contract-model/") or Path(row["file"]).suffix not in (".c", ".h", ".ps1"):
            continue
        ident = identity(root / row["file"])
        assert ident["bytes"] == row["bytes"] and ident["sha256"] == row["sha256"]
        source_guards.append(ident)
    assert len(source_guards) == 249
    atlas_path = PRIOR / "original-code-atlas.json"
    atlas = load(atlas_path)
    assert atlas["passed"] and len(atlas["rows"]) == atlas["physical_entries"] == 278
    code = atlas["rows"]
    receipt = load(PRIOR / "platform-c.json")
    pair_refs = []
    for key, values in receipt.items():
        if not key.endswith("_bodies") or not isinstance(values, list):
            continue
        for index, body in enumerate(values):
            if "original_va" not in body:
                continue
            for i, pair in enumerate(body.get("pc_relative_pairs", [])):
                pair_refs.append({"caller": body.get("name", body.get("symbol")), "caller_va": body["original_va"],
                                  "hi_pc": body["original_va"] + pair["hi_offset"], "lo_pc": body["original_va"] + pair["lo_offset"],
                                  "symbol": pair["symbol"], "target": pair["original_target"],
                                  "receipt_pointer": f"/{key}/{index}/pc_relative_pairs/{i}"})
    specs = [{"symbol": "__tsl9_vector_table", "original_base": 0x8038, "bytes": 328, "alignment": 4,
              "source": "target_vectors.c", "origin": "/reset_fidelity_bodies/0/pc_relative_pairs", "kind": "82 absolute vector records"},
             {"symbol": receipt["ble_readonly_data"]["name"], "original_base": receipt["ble_readonly_data"]["original_va"],
              "bytes": receipt["ble_readonly_data"]["bytes"], "alignment": 1, "source": "target_ble_platform.c",
              "origin": "/ble_readonly_data", "kind": "13-byte advertising descriptor including name bytes"}]
    for key, source in (("dispatch_tables", "target_dispatch.c"), ("mode_tables", "target_mode_setup.c"),
                        ("service_dispatch_tables", "target_service_dispatch.c")):
        for index, table in enumerate(receipt[key]):
            specs.append({"symbol": table["name"], "original_base": table["original_base"], "bytes": table["bytes"],
                          "alignment": 4, "source": source, "origin": f"/{key}/{index}", "kind": "relative branch table",
                          "ordinals": len(table["entries"]), "unique_case_targets": len({r["target"] for r in table["entries"]})})
    specs.sort(key=lambda r: r["original_base"])
    assert [(s["original_base"], s["bytes"]) for s in specs] == [(0x8038, 328), (0x19a84, 13), (0x1a318, 28), (0x1a33c, 28), (0x1a358, 32), (0x1a378, 1012)]
    assert sum(s["bytes"] for s in specs) == 1441
    for a, b in zip(specs, specs[1:]):
        assert a["original_base"] + a["bytes"] <= b["original_base"]
    mapping, aliases = [], receipt["internal_aliases"]
    assert len(aliases) == 43
    for spec in specs:
        matches = [r for r in pair_refs if r["symbol"] == spec["symbol"] and r["target"] == spec["original_base"]]
        assert len(matches) == 1
        overlaps = [r for r in code if spec["original_base"] < r["original_va"] + r["bytes"] and r["original_va"] < spec["original_base"] + spec["bytes"]]
        assert not overlaps
        mapping.append({**spec, "end_exclusive": spec["original_base"] + spec["bytes"],
                        "range_hex": [hex(spec["original_base"]), hex(spec["original_base"] + spec["bytes"])],
                        "origin_receipt": (PRIOR / "platform-c.json").as_posix(), "independent_numeric_PC_operand": matches[0],
                        "included_code_atlas_overlap_count": 0, "languages": []})
    aggregate_rows, component_rows, direct_sources = [], [], {}
    for language in ("c", "cpp"):
        rp = PRIOR / f"platform-{language}.json"
        j = load(rp)
        aggregate_id = identity(j["object"])
        assert aggregate_id["sha256"] == j["object_sha256"] and aggregate_id["bytes"] == j["object_bytes"]
        meta = elf_metadata(j["object"])
        assert atlas["platform_sha256"] == aggregate_id["sha256"]
        native_und = {s["name"] for s in meta["symbols"] if s["section"] == 0 and s["name"]}
        assert native_und == set(j["undefined_symbols"]) and len(native_und) == 221
        declared_not_read = []
        for path, sha in j["source_sha256"].items():
            if Path(path).suffix == ".bin":
                declared_not_read.append({"path": path, "sha256_from_retained_receipt_only": sha, "opened_by_this_worker": False})
                continue
            assert identity(path)["sha256"] == sha
            if Path(path).name in {s["source"] for s in specs}:
                direct_sources[Path(path).name] = identity(path)
        ro = readonly_sections(meta)
        assert len(ro) == 6 and sum(s["bytes"] for s in ro) == 1441
        funcs = [s for s in meta["symbols"] if s["section"] and s["type"] == 2]
        assert len(funcs) == 321 and len({(s["section"], s["value"], s["size"]) for s in funcs}) == 278
        symbol_map = {s["name"]: s for s in meta["symbols"]}
        for alias in aliases:
            a, b = symbol_map[alias["name"]], symbol_map[alias["target"]]
            assert (a["section"], a["value"], a["size"]) == (b["section"], b["value"], b["size"])
        relevant_components = []
        for comp in j["components"]:
            ident = identity(comp["object"])
            assert ident["sha256"] == comp["object_sha256"] and ident["bytes"] == comp["object_bytes"]
            cm = elf_metadata(comp["object"])
            source = next((Path(p).name for p in cm["file_symbols"] if p.endswith(".c")), None)
            section_rows = readonly_sections(cm)
            if section_rows:
                relevant_components.append({"source": source, "identity": ident, "readonly_sections": section_rows})
            for spec in mapping:
                named = [s for s in cm["symbols"] if s["name"] == spec["symbol"] and s["section"]]
                if not named:
                    continue
                assert len(named) == 1 and source == spec["source"]
                symbol = named[0]
                section = cm["sections"][symbol["section"]]
                assert symbol["type"] == 1 and symbol["size"] == spec["bytes"] and symbol["value"] == 0
                assert section["bytes"] == spec["bytes"] and section["flags"] == 2 and section["type"] == 1
                assert section["alignment"] == spec["alignment"] and section["address"] == 0
                aggregate_section = next(s for s in ro if s["name"] == section["name"])
                agg_symbol = symbol_map[spec["symbol"]]
                assert agg_symbol["section"] == aggregate_section["index"] and agg_symbol["size"] == spec["bytes"] and agg_symbol["value"] == 0
                assert not [f for f in funcs if f["section"] == aggregate_section["index"]]
                object_aliases = [s["name"] for s in meta["symbols"] if s["type"] == 1 and s["section"] == aggregate_section["index"] and s["value"] == 0]
                assert object_aliases == [spec["symbol"]]
                relocations = [r for r in meta["relocations"] if r["section_index"] == aggregate_section["index"]]
                wanted = {1: 62} if spec["symbol"] == "__tsl9_vector_table" else {} if spec["bytes"] == 13 else {35: spec["bytes"] // 4, 39: spec["bytes"] // 4}
                assert Counter(r["type"] for r in relocations) == wanted
                spec["languages"].append({"language": language, "input_object": ident, "input_section": section,
                    "symbol": symbol, "aggregate_section": aggregate_section, "aggregate_symbol": agg_symbol,
                    "OBJECT_names_at_base": object_aliases, "FUNCs_in_readonly_section": 0,
                    "relocation_types": dict(Counter(r["type"] for r in relocations)), "relocations": len(relocations)})
        assert len(relevant_components) == 5
        aggregate_rows.append({"language": language, "identity": aggregate_id, "readonly_sections": ro,
            "readonly_bytes": 1441, "readonly_relocations": sum(len([r for r in meta["relocations"] if r["section_index"] == s["index"]]) for s in ro),
            "UND": 221, "FUNC_names": 321, "physical_FUNCs": 278, "aliases_same_body": 43,
            "retained_original_firmware_guard_not_reopened": declared_not_read})
        component_rows.append({"language": language, "readonly_owning_components": relevant_components})
    assert all(len(s["languages"]) == 2 for s in mapping)
    vector = receipt["vector_slots"]
    assert len(vector) == 82 and sum(r["original_target"] == 0 for r in vector) == 20
    assert len({r["original_target"] for r in vector if r["original_target"]}) == 61

    def owner(target):
        matches = [r for r in code if r["original_va"] <= target < r["original_va"] + r["bytes"]]
        assert len(matches) == 1
        row = matches[0]
        return {"name": row["name"], "original_va": row["original_va"], "bytes": row["bytes"],
                "offset": target - row["original_va"], "aliases": [a["name"] for a in aliases if a["target"] == row["name"]]}

    vector_rows = [{"ordinal": r["word"], "original_record_address": 0x8038 + 4 * r["word"],
                    "original_target": r["original_target"], "symbol": r.get("symbol"), "kind": r["kind"],
                    "physical_code_owner": owner(r["original_target"]) if r["original_target"] else None} for r in vector]
    table_rows = []
    for key in ("dispatch_tables", "mode_tables", "service_dispatch_tables"):
        for t in receipt[key]:
            assert all(e["verified"] for e in t["entries"])
            table_rows.append({"name": t["name"], "original_base": t["original_base"], "ordinals": len(t["entries"]),
                "entries": [{"ordinal": e["ordinal"], "original_record_address": t["original_base"] + 4 * e["ordinal"],
                             "target": e["target"], "physical_code_owner": owner(e["target"]),
                             "expression": "case_label - table_base; ADD32+SUB32 retained"} for e in t["entries"]]})
    source_lines = []
    for name, ident in direct_sources.items():
        for number, line in enumerate(Path(ident["path"]).read_text(encoding="utf-8-sig").splitlines(), 1):
            if (".pushsection" in line and ".rodata" in line) or 'section(".tsl9_vectors")' in line or ("section(" in line and "advertising_19a84" in line):
                source_lines.append({"source": name, "line": number, "section_declaration": line.strip()})
    result = {"kind": "R66-all-retained-readonly-original-VA-map", "summary": {
        "readonly_bytes": 1441, "readonly_sections": 6, "readonly_component_owners": 5,
        "vector_records": 82, "vector_zero_records": 20, "vector_pointer_relocations": 62,
        "relative_table_words": 275, "relative_table_ADD_SUB_relocations": 550,
        "readonly_relocations_per_language": 612, "included_code_atlas_overlaps": 0,
        "all_source_model_inputs_guarded": 249, "native_UND_unchanged": 221},
        "mapping": mapping, "vector_records": vector_rows, "branch_table_records": table_rows,
        "source_section_declarations": source_lines,
        "linker_assertion_contract": [
            "Each output RO section must keep exactly its proven single input section, original base and exact size; no catch-all padding/data.",
            "ADDR and SIZEOF assertions must match all six ranges; enforce input alignment4 except AD alignment1.",
            "Keep all82 vector records,20zeros,62 R_RISCV_32 pointer relocs and correct referenced real functions/aliases.",
            "Keep275 relative words as ADD32-SUB32 expressions and case-owner relationships; do not turn section-relative placeholders into proven final values.",
            "Keep221 undefined providers; do not fabricate payloads/absolute binds to make layout appear closed.",
            "Place278 physical code bodies once;43 function aliases share addresses, have no extra allocation, and do not overlap these RO intervals."],
        "limits": ["Original addresses are proven by retained explicit original_base/original_va metadata plus independent caller PC operands, never by section names alone.",
            "ET_REL sh_addr0 means original placement has not happened in retained R65. R66 parent fixed-layout ET_REL still is not a runnable image/BIN.",
            "This is all allocated readonly bytes in retained native components, not all readonly bytes of original firmware.",
            "Unmapped gaps, opaque1A334/19A94/version/initialized data/ROM and221 unresolved providers must remain unknown; no gap fill or payload reads.",
            "No new original bytes/canonical/initialized data/ROM/protected body reads; no target compilation/execution/emulation/network/hardware."],
        "baseline": {"round": 65, "members": 367, "model_inputs": 249, "manifest": identity(manifest_path),
                     "live_destination_rehashed": False}, "input_guards": sorted(GUARDS.values(), key=lambda r: r["path"])}
    evidence = {"kind": "R66-C-CPP-readonly-section-and-symbol-evidence", "aggregates": aggregate_rows,
                "components": component_rows, "source_section_declarations": source_lines,
                "code_atlas": identity(atlas_path), "code_atlas_rows": 278,
                "all43_aliases_share_physical_body_metadata": True,
                "execution": {"target_compile": False, "execute_emulate": False, "network": False, "hardware": False,
                              "fresh_original_code_or_data_read": False, "original_firmware_rehashed": False}}
    for name, data in (("readonly-map.json", result), ("elf-evidence.json", evidence)):
        out = OWN / name
        assert not out.exists()
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "summary": result["summary"], "guards": len(result["input_guards"]),
                      "outputs": [identity(OWN / n) for n in ("readonly-map.json", "elf-evidence.json")]}))


if __name__ == "__main__":
    audit()
