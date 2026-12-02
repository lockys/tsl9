"""R64: retained ELF/source-metadata audit only; never opens target firmware."""
import hashlib
import json
import re
import struct
from collections import Counter, deque
from pathlib import Path

BASE = Path("apk-analysis/tsl9-function-hardware")
PRIOR = BASE / "sixty-third-round"
OWN = BASE / "sixty-fourth-round/independent-startup-frontier"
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
    """ELF32 metadata only. No text/data-section decoding or execution."""
    identity(path)
    data = Path(path).read_bytes()
    header = struct.unpack_from("<16sHHIIIIIHHHHHH", data, 0)
    assert header[0][:6] == b"\x7fELF\x01\x01" and header[1:3] == (1, 243)
    raw = [struct.unpack_from("<IIIIIIIIII", data, header[6] + i * header[11]) for i in range(header[12])]
    names_header = raw[header[13]]
    names = data[names_header[4]:names_header[4] + names_header[5]]

    def string(table, offset):
        return table[offset:table.find(b"\0", offset)].decode("ascii")

    sections = [{"name": string(names, s[0]), "type": s[1], "offset": s[4], "bytes": s[5],
                 "link": s[6], "info": s[7], "entsize": s[9]} for s in raw]
    tables, symbols = {}, []
    for index, s in enumerate(raw):
        if s[1] != 2:
            continue
        z = raw[s[6]]
        strings = data[z[4]:z[4] + z[5]]
        rows = []
        for offset in range(s[4], s[4] + s[5], s[9]):
            name, value, size, info, other, section = struct.unpack_from("<IIIBBH", data, offset)
            row = {"name": string(strings, name), "value": value, "size": size, "binding": info >> 4,
                   "type": info & 15, "visibility": other & 3, "section": section}
            rows.append(row)
            if row["name"]:
                symbols.append(row)
        tables[index] = rows
    relocations = []
    for s in sections:
        if s["type"] not in (4, 9):
            continue
        for offset in range(s["offset"], s["offset"] + s["bytes"], s["entsize"]):
            place, info = struct.unpack_from("<II", data, offset)
            symbol = tables[s["link"]][info >> 8]
            relocations.append({"section": sections[s["info"]]["name"], "section_index": s["info"],
                                "offset": place, "type": info & 255, "symbol": symbol["name"],
                                "defined": symbol["section"] != 0,
                                "addend": struct.unpack_from("<i", data, offset + 8)[0] if s["type"] == 4 else None})
    return {"sections": sections, "symbols": symbols, "relocations": relocations,
            "file_symbols": [s["name"] for s in symbols if s["type"] == 4]}


def bodies(receipt):
    return [(key, i, row) for key, values in receipt.items() if key.endswith("_bodies") and isinstance(values, list)
            for i, row in enumerate(values) if isinstance(row, dict) and "original_va" in row]


def shortest(graph, start, targets):
    queue, seen = deque([(start, [start])]), {start}
    while queue:
        node, route = queue.popleft()
        if node in targets:
            return [hex(v) for v in route]
        for target in sorted(graph.get(node, [])):
            if target not in seen:
                seen.add(target)
                queue.append((target, route + [target]))
    return None


def function_source(text, name):
    match = re.search(r"(?:static\s+)?void\s+" + re.escape(name) + r"\(void\)\s*\{", text)
    assert match, name
    end = text.index("\n}", match.end()) + 2
    return {"start_line": text.count("\n", 0, match.start()) + 1,
            "end_line": text.count("\n", 0, end) + 1,
            "text": text[match.start():end]}


def audit():
    receipt = load(PRIOR / "platform-c.json")
    previous = load(PRIOR / "independent-critical-mapping/dependency-evidence.json")
    assert identity(PRIOR / "independent-critical-mapping/dependency-evidence.json")["sha256"] == "c158ea6ae4a81e9c4556d141afdf3c3bb871b94381c5d82c99ad66564f14b0e2"
    undefined = set(receipt["undefined_symbols"])
    assert len(undefined) == 222
    rows = bodies(receipt)
    names = {row.get("name", row.get("symbol")): row for _, _, row in rows}
    by_va = {row["original_va"]: row for _, _, row in rows}
    references = {symbol: [] for symbol in undefined}
    lookup, graph = {}, {}
    all_direct = []
    for key, index, body in rows:
        name, va = body.get("name", body.get("symbol")), body["original_va"]
        for kind in ("symbolic_jumps", "pc_relative_pairs"):
            for i, item in enumerate(body.get(kind, [])):
                direct = kind == "symbolic_jumps"
                if direct:
                    graph.setdefault(va, set()).add(item["original_target"])
                off = item["offset"] if direct else item["hi_offset"]
                row = {"kind": "direct-code" if direct else "PC-address", "caller": name,
                       "caller_va": hex(va), "pc": hex(va + off), "target": hex(item["original_target"]),
                       "symbol": item["symbol"], "bytes": item.get("bytes"), "addend": item.get("addend", 0),
                       "low_pc": None if direct else hex(va + item["lo_offset"]),
                       "receipt": (PRIOR / "platform-c.json").as_posix(), "pointer": f"/{key}/{index}/{kind}/{i}"}
                if direct:
                    all_direct.append(row)
                if item["symbol"] in undefined:
                    references[item["symbol"]].append(row)
                    lookup[(name, item["symbol"], off)] = row
    for old in previous["symbols"]:
        for row in old["original_metadata_references"]:
            if row.get("caller") == "tsl9_reset_entry" and old["symbol"] in undefined:
                references[old["symbol"]].append({"kind": row["kind"], "caller": row["caller"],
                    "caller_va": row["original_caller_va"], "pc": row["original_pc"], "target": row["original_target"],
                    "symbol": old["symbol"], "receipt": (PRIOR / "independent-critical-mapping/dependency-evidence.json").as_posix(),
                    "basis": "reused retained R63 reset-role metadata; no original read in R64"})
    sources, declarations = {}, {s: [] for s in undefined}
    for path, expected in receipt["source_sha256"].items():
        if Path(path).suffix != ".c":
            continue
        ident = identity(path)
        assert ident["sha256"] == expected
        text = Path(path).read_text(encoding="utf-8-sig")
        sources[Path(path).name] = {"identity": ident, "text": text}
        for match in re.finditer(r"\bextern\s+[^;]+;", text, re.S):
            declaration = match.group(0)
            for symbol in undefined:
                if re.search(r"\b" + re.escape(symbol) + r"\b", declaration):
                    declarations[symbol].append({"source": Path(path).name, "line": text.count("\n", 0, match.start()) + 1,
                        "declaration": " ".join(declaration.split()),
                        "function_carrier": bool(re.search(r"\b" + re.escape(symbol) + r"\s*\(", declaration))})
    assert len(sources) == 32
    aggregates, component_languages = [], {}
    for language in ("c", "cpp"):
        source = load(PRIOR / f"platform-{language}.json")
        assert source["passed"] is True
        obj = identity(source["object"])
        assert obj["sha256"] == source["object_sha256"] and obj["bytes"] == source["object_bytes"]
        metadata = elf_metadata(source["object"])
        actual = {s["name"] for s in metadata["symbols"] if s["section"] == 0 and s["name"]}
        assert actual == undefined == set(source["undefined_symbols"])
        aggregate = {"language": language, "receipt": identity(PRIOR / f"platform-{language}.json"),
                     "ELF": obj, "UND_equal": True}
        components = []
        for component in source["components"]:
            ident = identity(component["object"])
            assert ident["sha256"] == component["object_sha256"] and ident["bytes"] == component["object_bytes"]
            meta = elf_metadata(component["object"])
            matching = [Path(p).name for p in meta["file_symbols"] if Path(p).name in sources]
            name = matching[0] if matching else Path(component["object"]).stem.rsplit("-", 1)[0] + ".c"
            assert name in sources
            components.append({"source": name, "identity": ident, "metadata": meta})
        assert len(components) == 32
        component_languages[language] = components
        aggregates.append(aggregate)
    native_refs = {s: [] for s in undefined}
    for component in component_languages["c"]:
        meta = component["metadata"]
        funcs = [s for s in meta["symbols"] if s["type"] == 2 and s["section"] != 0]
        for reloc in meta["relocations"]:
            if reloc["symbol"] not in undefined:
                continue
            owners = [s for s in funcs if s["section"] == reloc["section_index"] and s["value"] <= reloc["offset"] < s["value"] + s["size"]]
            owners.sort(key=lambda s: (s["name"] not in names, s["binding"] != 0, s["name"]))
            owner = owners[0] if owners else None
            original = lookup.get((owner["name"], reloc["symbol"], reloc["offset"] - owner["value"])) if owner else None
            if owner and owner["name"] == "tsl9_reset_entry":
                original = next((r for r in references[reloc["symbol"]] if r["caller"] == owner["name"]), original)
            native_refs[reloc["symbol"]].append({**reloc, "source": component["source"],
                "function": owner["name"] if owner else None, "original_pc": original["pc"] if original else None})
    roots = {"ordered_init": 0x922e, "runtime_entry": 0x8fe6, "BLE_init": 0x8e82,
             "service_111d2": 0x111d2, "service_event_11844": 0x11844,
             "service_primitive_15378": 0x15378, "command_dispatch_14af8": 0x14af8}
    symbols = []
    for symbol in sorted(undefined):
        refs = references[symbol]
        direct = [r for r in refs if r["kind"] == "direct-code"]
        if symbol == "__tsl9_rom_entry":
            role = "resident-ROM-handoff"
        elif direct:
            role = "direct-code-callee"
        elif any(d["function_carrier"] for d in declarations[symbol]):
            role = "declared-code-address-only"
        elif re.match(r"tsl9_(?:dispatch|control|mode|service)_reference_", symbol):
            role = "opaque-address-only"
        elif declarations[symbol] or any(r["caller"] == "tsl9_reset_entry" for r in refs):
            role = "data-or-layout-address"
        else:
            role = "unclassified"
        targets = {int(r["target"], 0) for r in refs}
        symbols.append({"symbol": symbol, "role": role, "owner_sources": sorted({r["source"] for r in native_refs[symbol]}),
                        "original_references": refs, "native_relocations": native_refs[symbol],
                        "declarations": declarations[symbol], "direct_sites": len(direct),
                        "potential_direct_paths": {name: shortest(graph, root, targets) for name, root in roots.items()}})
    roles = dict(Counter(s["role"] for s in symbols))
    assert roles == {"data-or-layout-address": 60, "resident-ROM-handoff": 1, "opaque-address-only": 6,
                     "direct-code-callee": 150, "declared-code-address-only": 5}, roles
    orphans = [s["symbol"] for s in symbols if not s["native_relocations"]]
    unmapped = [{"symbol": s["symbol"], **r} for s in symbols for r in s["native_relocations"] if r["original_pc"] is None]
    assert not orphans and not unmapped, (orphans, unmapped)
    init_source = function_source(sources["target_runtime_entry.c"]["text"], "entry_922e")
    assert not re.search(r'"(?:beq|bne|blt|bge|jalr|jr)\b', init_source["text"])
    init = []
    aggregate_symbols = {s["name"]: s for s in elf_metadata(receipt["object"])["symbols"]}
    for edge in by_va[0x922e]["symbolic_jumps"]:
        symbol = edge["symbol"]
        assert aggregate_symbols[symbol]["section"] != 0
        kind = "rd0-tail-after-RA-SP-restore" if edge["offset"] == 60 else "rd1-call"
        init.append({"pc": hex(0x922e + edge["offset"]), "target": hex(edge["original_target"]),
                     "symbol": symbol, "bytes": edge["bytes"], "relocation_type": edge["relocation_type"],
                     "transfer": kind, "defined_in_actual_C_ELF": True})
    assert len(init) == 15 and '"j tsl9_runtime_unported_179ca' in init_source["text"]
    clock = []
    clock_names = {"sc_init", "sc_run", "sc_native_init", "tsl9_sc_native_core"}
    for language, components in component_languages.items():
        component = next(c for c in components if c["source"] == "startup_clock.c")
        meta = component["metadata"]
        funcs = [s for s in meta["symbols"] if s["type"] == 2 and s["section"] != 0]
        backend = next(s for s in meta["symbols"] if s["name"] in ("native_backend", "_ZL14native_backend"))
        ro = [s for s in meta["sections"] if s["name"].startswith(".rodata")]
        external = [{"owner_source": c["source"], **r} for c in components if c["source"] != "startup_clock.c"
                    for r in c["metadata"]["relocations"] if r["symbol"] in clock_names]
        assert len(funcs) == 10 and backend["size"] == 12 and sum(s["bytes"] for s in ro) == 12
        assert len(external) == 1 and external[0]["symbol"] == "sc_native_init" and external[0]["type"] == 19
        clock.append({"language": language, "component": component["identity"], "functions": funcs,
                      "sum_FUNC_sizes": sum(f["size"] for f in funcs), "native_backend": backend,
                      "readonly_section_metadata": ro, "cross_component_references": external})
    ctext = sources["startup_clock.c"]["text"]
    assert '"addi sp,sp,-48' in ctext and '"call tsl9_sc_native_core' in ctext
    classifications = Counter()
    for item in symbols:
        if item["role"] == "direct-code-callee":
            owners = {r["caller_va"] for r in item["original_references"] if r["kind"] == "direct-code"}
            classifications["sole-immediate-command-dispatch-owner" if owners == {"0x14af8"} else
                            "sole-immediate-service-primitive-owner" if owners == {"0x15378"} else "other-or-shared-immediate-owner"] += 1
    summary = {"UND": 222, "roles": roles, "C_components": 32, "C_CPP_UND_equal": True,
               "direct_UND_sites": sum(s["direct_sites"] for s in symbols),
               "direct_UND_immediate_owner_classes": dict(classifications),
               "UND_native_relocations": sum(len(s["native_relocations"]) for s in symbols),
               "unmapped_original_sites": len(unmapped), "orphans": orphans}
    evidence = {"kind": "R64-retained-R63-222-UND-owner-inventory", "summary": summary, "aggregates": aggregates,
                "symbols": symbols, "body_ledger_known_direct_edges": len(all_direct),
                "limits": ["Direct syntactic paths ignore branch predicates, return/block/fault behavior and indirect targets.",
                           "Pointer/data declarations are address carriers, not proof of physical provider ABI or contents.",
                           "Source scan is not a complete machine-register/indirect-call proof.",
                           "Inputs are retained R63 native sources/ELFs/receipts; no original firmware/canonical read."],
                "execution": {"compile": False, "target_execute_emulate": False, "network": False, "hardware": False,
                              "raw_firmware_or_initialized_data_read": False}}
    frontier = {"kind": "R64-ordered-init-and-original-startup-gap", "baseline": {
        "phase": "R63-delivered-baseline; R64-independent-retained-metadata-only",
        "product_members": 355, "model_inputs": 243,
        "manifest_sha256_parent_supplied": "fcde35f804b3a316c60d85ab603d00b494c04c8f2d8d87d51f2446ab87e24e68",
        "verification_sha256_parent_supplied": "e1d499da256152cef07ddb5f74eefe36cd369b028585ff74094252f493b0ee66",
        "destination_rehashed_by_this_worker": False},
        "entry": {"original_va": "0x8fe6", "init_call_pc": "0x8fea", "main_call_pc": "0x8fec",
                  "condition": "Runtime entry must be reached; init must return before main call."},
        "init_source": {"source": sources["target_runtime_entry.c"]["identity"],
                        "function": "entry_922e", "start_line": init_source["start_line"], "end_line": init_source["end_line"],
                        "no_local_conditional_or_indirect_branch": True,
                        "stale_source_comment": "14 callees unported is historical prose; all15 targets are defined in current ELF."},
        "ordered_init_edges": init,
        "ordered_limit": "All15 callsites are unconditional locally. Each later edge is attempted only if prior callees return normally; MMIO polls/ROM/data providers may block or fail. Last edge restores caller RA/SP then tails.",
        "BLE_init_direct_calls": [{"pc": hex(0x8e82 + e["offset"]), "target": hex(e["original_target"]),
                                  "symbol": e["symbol"], "defined": aggregate_symbols[e["symbol"]]["section"] != 0}
                                 for e in by_va[0x8e82]["symbolic_jumps"]],
        "legacy_clock": {"source": sources["startup_clock.c"]["identity"], "languages": clock,
            "source_shim_frame_bytes": 48, "source_calls_private_C_core": True,
            "original_SystemInit_extent_parent_supplied": "0x1849e..0x18588 (234B leaf); not reread by this worker",
            "recommended_action": "Replace platform startup_clock component with exact native SystemInit implementation while preserving legacy host source/tests separately.",
            "binding_obligation": "Preserve actual reset sc_native_init binding or explicitly verify intended replacement symbol/relocation. Preserve original register/CSR/MMIO/poll/return contract.",
            "goal_alignment": "Removes introduced48B stack/call and compiler-generated helpers/12B backend RO, reducing divergence before runtime entry; does not prove linked layout, ROM provider or physical startup."},
        "critical_frontier": [
            {"kind": "pre-runtime-handoff", "symbols": ["__tsl9_rom_entry"], "status": "UND; original numeric origin0x40000 retained; actual resident bytes/entry/return behavior unknown."},
            {"kind": "reset-layout", "symbols": ["__tsl9_data_load", "__tsl9_data_start", "__tsl9_data_end", "__tsl9_bss_start", "__tsl9_bss_end"], "status": "Explicit linker obligations; known original numeric origins do not allocate/preserve data or prove final image."},
            {"kind": "init-path-protected-code", "symbols": ["tsl9_runtime_unported_18caa", "tsl9_runtime_unported_935c"], "status": "Possible known-direct init paths remain; bodies deliberately opaque. Do not replace with fabricated success or read identities."},
            {"kind": "BLE-ROM-and-RAM-callbacks", "symbols": ["tsl9_runtime_unported_87c4", "tsl9_runtime_unported_85e2", "__tsl9_ble_service_callbacks"], "status": "Address/provider obligations; indirect execution/physical ABI unavailable. Current HAL RAM8-to-GP384 cache writer is retained; provider value still unknown."},
            {"kind": "service-and-command-frontier", "status": "150 direct UND classified by actual immediate owner; events/commands may be reachable only conditionally. High incoming count does not make a service function mandatory boot."},
            {"kind": "OTA", "status": "Native linked graph does not establish complete BLE receive/dispatch/Flash/boot acceptance. Protected13E6A remains an external model boundary, not an invented direct edge in this graph."}],
        "summary": summary,
        "observation_correction": {"initial_exit": 1, "exception": "StopIteration at backend exact-name lookup in C++ component",
            "initial_expression": "next(s for s in meta['symbols'] if s['name'] == 'native_backend')",
            "corrected_expression": "accept exactly native_backend or _ZL14native_backend",
            "evidence": "Actual C++ symbol is local OBJECT _ZL14native_backend, size12 in .rodata; no source/native/oracle change.",
            "initial_outputs_created": False},
        "input_guards": sorted(GUARDS.values(), key=lambda x: x["path"])}
    for name, value in (("dependency-evidence.json", evidence), ("startup-frontier.json", frontier)):
        path = OWN / name
        assert not path.exists(), path
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"summary": summary, "outputs": [identity(OWN / n) for n in ("dependency-evidence.json", "startup-frontier.json")],
                      "input_guard_count": len(frontier["input_guards"]), "clock_FUNC_sizes": [c["sum_FUNC_sizes"] for c in clock]}))


if __name__ == "__main__":
    audit()
