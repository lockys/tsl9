"""R55 bounded parent-spec reconciliation; never opens original BIN/data."""
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
ROUND = OWN.parent
BASE = ROUND.parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    inputs = [OWN / "candidate-evidence.json", OWN / "helpers-extended-evidence.json",
              OWN / "classification-evidence.json", ROUND / "plan.md",
              ROUND / "native-specs.json", ROUND / "candidate-evidence.json",
              BASE / "thirty-ninth-round/native-specs.json",
              BASE / "forty-first-round/native-specs.json"]
    guards = [{"path": str(p), "sha256": sha(p), "bytes": p.stat().st_size} for p in inputs]
    initial, extended, classified = [read(p) for p in inputs[:3]]
    specs, fresh = read(inputs[4]), read(inputs[5])
    owned = {}
    for r in initial["ranges"] + extended["ranges"]:
        for op in r["body"]:
            if op["addr"] in owned:
                assert owned[op["addr"]] == op
            owned[op["addr"]] = op
    expected_bounds = [(int(x["start"], 16), int(x["end_exclusive"], 16))
                       for x in classified["complete_functions"]]
    assert [(f["start"], f["start"] + f["bytes"]) for f in specs["functions"]] == expected_bounds
    parent_fresh = {f["start"]: f for f in fresh["functions"]}
    functions = []
    for f in specs["functions"]:
        start, end = f["start"], f["start"] + f["bytes"]
        own_ops = [owned[a] for a in sorted(owned) if start <= a < end]
        assert sum(o["size"] for o in own_ops) == end - start
        assert [(o["addr"], o["size"], o["bytes"], o["opcode"]) for o in own_ops] == [
            (o["addr"], o["size"], o["bytes"], o["opcode"]) for o in f["ops"]]
        assert [(o["addr"], o["size"], o["bytes"], o["opcode"]) for o in own_ops] == [
            (o["addr"], o["size"], o["bytes"], o["opcode"]) for o in parent_fresh[start]["ops"]]
        own_calls = [x for x in classified["direct_calls"] if int(x["function"], 16) == start]
        assert [(start + c["offset"], c["target"]) for c in f["calls"]] == [
            (int(c["site"], 16), int(c["target"], 16)) for c in own_calls]
        for c in f["calls"]:
            raw = int.from_bytes(bytes.fromhex(owned[start + c["offset"]]["bytes"]), "little")
            assert c["width"] == 4 and c["rd"] == ((raw >> 7) & 31) == 1
        own_pairs = [x for x in classified["PC_pair_targets"] if int(x["function"], 16) == start]
        assert [(start + p["offset"], start + p["lo_offset"], p["original_target"]) for p in f["pairs"]] == [
            (int(p["hi_site"], 16), int(p["lo_site"], 16), int(p["target"], 16)) for p in own_pairs]
        for p in f["pairs"]:
            raw = int.from_bytes(bytes.fromhex(owned[start + p["lo_offset"]]["bytes"]), "little")
            assert p["lo_type"] == (25 if raw & 127 == 35 else 24)
        functions.append({"name": f["name"], "start": hex(start), "end_exclusive": hex(end),
                          "instructions": len(own_ops), "bytes": end-start,
                          "owned_canonical_matches_parent_fresh_and_specs": True,
                          "direct_JAL_count": len(f["calls"]), "PC_pair_count": len(f["pairs"])})
    # Metadata only: old numeric origins, no body/data contents are decoded.
    origins = {}
    for p in inputs[6:]:
        old = read(p)
        for f in (old if isinstance(old, list) else old["functions"]):
            for pair in f.get("pairs", []):
                if pair["symbol"] in {"__tsl9_config_records", "__tsl9_ble_connections_36",
                                      "__tsl9_ble_service_state_12", "__tsl9_ble_service_state_24"}:
                    value = pair["original_target"] - pair.get("addend", 0)
                    origins.setdefault(pair["symbol"], set()).add(value)
    expected_origins = {"__tsl9_config_records": 0x2000c790,
                        "__tsl9_ble_connections_36": 0x2000bfe8,
                        "__tsl9_ble_service_state_12": 0x2000bfc4,
                        "__tsl9_ble_service_state_24": 0x2000bfd0}
    assert origins == {k: {v} for k, v in expected_origins.items()}
    pairs = [p for f in specs["functions"] for p in f["pairs"]]
    for p in pairs:
        if p["symbol"] in expected_origins:
            assert p["original_target"] == expected_origins[p["symbol"]] + p["addend"]
    calls = [c for f in specs["functions"] for c in f["calls"]]
    assert len(functions) == 7 and sum(f["bytes"] for f in functions) == 992
    assert sum(f["instructions"] for f in functions) == 352
    assert len(pairs) == 22 and len(calls) == 12
    assert len(specs["undefined_symbols"]) == 9 and specs["tables"] == []
    assert sum(f["public"] for f in specs["functions"]) == 2
    assert all(g["sha256"] == sha(Path(g["path"])) for g in guards)
    result = {"schema": "r55-independent-plan-reconciliation-v1", "pass": True,
              "source_tool_sha256": sha(Path(__file__)), "inputs": guards,
              "functions": functions, "instructions": 352, "code_bytes": 992,
              "direct_calls_rd1": 12, "PC_pairs": 22, "expected_relocations": 56,
              "undefined_symbols": specs["undefined_symbols"],
              "old_metadata_numeric_origins": {k: hex(v) for k, v in expected_origins.items()},
              "origin_proof_limit": "numeric address provenance only; no allocation, struct identity or physical RAM proof",
              "fresh_engine_run_by_this_worker": False,
              "original_BIN_read_by_this_worker": False,
              "parent_retained_fresh_records_compared": True,
              "data_contents_read": False, "compiled": False,
              "network": False, "hardware": False, "target_executed": False, "emulation": False}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
