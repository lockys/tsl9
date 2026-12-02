"""Operand-only canonical mapping plus existing native ELF/source metadata."""
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/sixtieth-round/independent-event-mapping")
CANON = Path("apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json")
R59 = Path("apk-analysis/tsl9-function-hardware/fifty-ninth-round")
DIRECT = (0x111d2, 0x17dfa, 0x10d2e, 0x10bdc, 0x10cfe, 0x9102, 0x10c48, 0x8386)
BASES = {0x2000bfc4: "__tsl9_ble_service_state_12", 0x2000bfd0: "__tsl9_ble_service_state_24",
         0x2000bfe8: "__tsl9_ble_connections_36"}
SOURCE_NAMES = ("target_ble_service_events.c", "target_scheduler_gpio.c")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ident(p):
    b = p.read_bytes()
    return {"path": p.as_posix(), "bytes": len(b), "sha256": sha(b)}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def integer(x):
    return int(x, 0) if isinstance(x, str) else x


def elf_symbols(p):
    # Read only ELF header/section/symbol/string metadata; never decode or execute text.
    b = p.read_bytes()
    h = struct.unpack_from("<16sHHIIIIIHHHHHH", b, 0)
    assert h[0][:6] == b"\x7fELF\x01\x01" and h[1] == 1 and h[2] == 243
    shoff, entsize, count = h[6], h[11], h[12]
    sections = [struct.unpack_from("<IIIIIIIIII", b, shoff+i*entsize) for i in range(count)]
    symbols = []
    for sec in sections:
        if sec[1] != 2:
            continue
        st = sections[sec[6]]
        strings = b[st[4]:st[4]+st[5]]
        for off in range(sec[4], sec[4]+sec[5], sec[9]):
            name, value, size, info, other, index = struct.unpack_from("<IIIBBH", b, off)
            end = strings.find(b"\0", name)
            text = strings[name:end].decode("ascii")
            if text:
                symbols.append({"name": text, "value": value, "size": size, "binding": info >> 4,
                                "type": info & 15, "visibility": other & 3, "section": index})
    return symbols


def main():
    assert ident(CANON)["sha256"] == "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    # Only permitted code operands survive extraction. No canonical bytes/esil/data fields retained.
    selected = [{k: row[k] for k in ("addr", "size", "opcode", "jump") if k in row}
                for row in load(CANON) if 0x11844 <= row["addr"] < 0x12388]
    assert len(selected) == 915 and sum(r["size"] for r in selected) == 2884
    assert selected[0]["addr"] == 0x11844
    for a, b in zip(selected, selected[1:]):
        assert a["addr"] + a["size"] == b["addr"]
    assert selected[-1]["addr"] + selected[-1]["size"] == 0x12388
    pairs = []
    for i, row in enumerate(selected):
        m = re.fullmatch(r"auipc (\w+), (0x[0-9a-f]+|[-0-9]+)", row["opcode"])
        if not m:
            continue
        low = selected[i+1]
        a = re.fullmatch(r"addi (\w+), (\w+), (-?(?:0x[0-9a-f]+|[0-9]+))", low["opcode"])
        mem = re.fullmatch(r"(\w+) (\w+), (-?(?:0x[0-9a-f]+|[0-9]+))\((\w+)\)", low["opcode"])
        assert a or mem
        assert (a[2] if a else mem[4]) == m[1]
        immediate = int(a[3] if a else mem[3], 0)
        target = (row["addr"] + (int(m[2], 0) << 12) + immediate) & 0xffffffff
        pairs.append({"hi_pc": hex(row["addr"]), "lo_pc": hex(low["addr"]),
                      "hi_opcode": row["opcode"], "lo_opcode": low["opcode"],
                      "target": hex(target), "numeric_target": target,
                      "low_form": "S" if low["opcode"].split()[0] in ("sb", "sh", "sw") else "I"})
    assert len(pairs) == 46
    direct = []
    for row in selected:
        m = re.fullmatch(r"jal (\w+), (0x[0-9a-f]+)", row["opcode"])
        if m:
            target = int(m[2], 0)
            if not 0x11844 <= target < 0x12388:
                assert target in DIRECT
                direct.append({"pc": hex(row["addr"]), "target": hex(target), "rd": m[1], "width": row["size"]})
    assert {int(r["target"], 0) for r in direct} == set(DIRECT)
    j = load(R59 / "platform-c.json")
    bodies = [(key, row) for key, rows in j.items() if key.endswith("_bodies") and isinstance(rows, list)
              for row in rows if isinstance(row, dict) and "original_va" in row]
    origins = {}
    for base, symbol in BASES.items():
        evidence = []
        for key, body in bodies:
            for n, pair in enumerate(body.get("pc_relative_pairs", [])):
                if pair["symbol"] == symbol and pair["original_target"] - pair["addend"] == base:
                    assert pair["anchor_verified"]
                    evidence.append({"file": (R59 / "platform-c.json").as_posix(),
                        "json_pointer": f"/{key}/{j[key].index(body)}/pc_relative_pairs/{n}",
                        "body": body["name"], "original_hi_pc": hex(integer(body["original_va"]) + pair["hi_offset"]),
                        "original_low_pc": hex(integer(body["original_va"]) + pair["lo_offset"]),
                        "original_target": hex(pair["original_target"]), "symbol": symbol,
                        "addend": pair["addend"], "numeric_base": hex(base), "anchor_verified": True})
        assert evidence
        evidence.sort(key=lambda p: (abs(p["addend"]), int(p["original_hi_pc"], 0)))
        origins[symbol] = evidence[0]
    ram_targets = sorted({p["numeric_target"] for p in pairs if 0x20000000 <= p["numeric_target"] < 0x30000000})
    ram_map = []
    for target in ram_targets:
        base = 0x2000bfc4 if target < 0x2000bfd0 else 0x2000bfd0 if target < 0x2000bfe8 else 0x2000bfe8
        assert base in BASES
        ram_map.append({"target": hex(target), "symbol": BASES[base], "addend": target-base,
                        "base": hex(base), "origin_evidence": origins[BASES[base]],
                        "pair_sites": [p["hi_pc"] for p in pairs if p["numeric_target"] == target]})
    assert len(ram_map) == 14
    opaque_targets = sorted({p["numeric_target"] for p in pairs} - set(ram_targets))
    assert len(opaque_targets) == 18 and 0x94e6 in opaque_targets
    sources = []
    for name in SOURCE_NAMES:
        matches = [(path, value) for path, value in j["source_sha256"].items() if Path(path).name == name]
        assert len(matches) == 1
        path, expected_sha = matches[0]
        p = Path(path)
        identity = ident(p)
        assert identity["sha256"] == expected_sha
        names = ("tsl9_service_events_dispatch_111d2", "tsl9_service_events_scan_10c48",
                 "tsl9_sgpio_register_9102", "tsl9_internal_scheduler_register_9102")
        lines = [{"line": n, "text": line} for n, line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), 1)
                 if any(s in line for s in names) and ("void " in line or "alias(" in line)]
        sources.append({"identity": identity, "selected_declaration_alias_lines": lines})
    elf_proofs = []
    for suffix in ("c", "cpp"):
        receipt = R59 / f"platform-{suffix}.json"
        r = load(receipt)
        elf = Path(r["object"])
        identity = ident(elf)
        assert identity["sha256"] == r["object_sha256"] and identity["bytes"] == r["object_bytes"]
        symbols = elf_symbols(elf)
        by_name = {s["name"]: s for s in symbols}
        private = []
        for symbol, size in (("tsl9_service_events_dispatch_111d2", 236), ("tsl9_service_events_scan_10c48", 182)):
            s = by_name[symbol]
            assert s["binding"] == 0 and s["type"] == 2 and s["size"] == size and s["section"] != 0
            aliases = [a for a in symbols if a["name"] != symbol and a["type"] == 2
                       and a["binding"] == 1 and (a["section"], a["value"], a["size"]) == (s["section"], s["value"], s["size"])]
            assert not aliases
            private.append({"symbol": s, "global_same_body_aliases": aliases})
        old = by_name["tsl9_sgpio_register_9102"]
        alias = by_name["tsl9_internal_scheduler_register_9102"]
        assert alias["binding"] == 1 and alias["type"] == 2 and alias["visibility"] == 2
        assert (old["section"], old["value"], old["size"]) == (alias["section"], alias["value"], alias["size"]) and old["size"] == 300
        matched = {hex(t): [s for s in symbols if re.search(rf"_{t:x}$", s["name"])] for t in DIRECT + (0x94e6,)}
        data_symbols = [by_name[symbol] for symbol in BASES.values()]
        assert all(s["section"] == 0 for s in data_symbols)
        elf_proofs.append({"receipt": ident(receipt), "elf": identity, "metadata_only": True,
                          "private_shared_candidates": private, "existing_scheduler_alias": {"private": old, "alias": alias},
                          "suffix_symbol_matches": matched, "data_symbols": data_symbols})
    callees = []
    for target in DIRECT:
        matches = [{"ledger": key, "name": row.get("name", row.get("symbol")),
                    "original_va": hex(integer(row["original_va"])),
                    "expected_bytes": row.get("expected_bytes", row.get("bytes"))}
                   for key, row in bodies if integer(row["original_va"]) == target]
        callees.append({"target": hex(target), "call_sites": [r for r in direct if int(r["target"],0)==target],
                        "existing_native_body_ledger": matches,
                        "status": "reuse-existing-hidden-alias" if target==0x9102 else
                                  "new-strong-hidden-same-body-alias-needed" if target in (0x111d2,0x10c48) else
                                  "no-existing-native-definition; introduce-explicit-UND"})
    out = {"kind": "R60-independent-event-existing-symbol-and-data-map", "scope": "11844<=PC<12388 canonical operands only",
        "inputs": [ident(CANON), ident(R59 / "platform-c.json"), ident(R59 / "platform-cpp.json")],
        "source_identities": sources, "instruction_count": len(selected), "byte_extent": 2884,
        "original_bytes_extracted": False, "instruction_operands": selected,
        "pair_count": len(pairs), "pairs": pairs, "unique_numeric_targets": len({p["numeric_target"] for p in pairs}),
        "ram_mapping": ram_map, "base_origins": origins,
        "new_unique_opaque_references": [{"address": hex(t), "contents_read": False,
            "classification": "address-only-role-unknown; not a function/callback assertion" if t==0x94e6 else "flash-address-only opaque data reference",
            "pair_sites": [p["hi_pc"] for p in pairs if p["numeric_target"]==t]} for t in opaque_targets],
        "direct_edge_count": len(direct), "direct_target_count": len(callees), "direct_mapping": callees,
        "ELF_metadata": elf_proofs,
        "limits": ["Numeric addend relations do not establish structure identity, allocation, length or contents.",
                   "No downstream original body or initialized data read. Existing reconstructed source declarations and metadata only.",
                   "No compiler, target execution, emulation, network, hardware or new firmware bytes.",
                   "No existing native definition is a bounded statement about R59's retained body ledger and ELF metadata."]}
    output = OWN / "mapping-evidence.json"
    output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": ident(output), "instructions": len(selected), "extent": 2884,
                      "pairs": len(pairs), "RAM_unique": len(ram_map), "new_opaque_unique": len(opaque_targets),
                      "direct_edges": len(direct), "direct_targets": len(callees),
                      "ELFs": [{"bytes": p["elf"]["bytes"], "sha256": p["elf"]["sha256"]} for p in elf_proofs]}))


if __name__ == "__main__":
    main()
