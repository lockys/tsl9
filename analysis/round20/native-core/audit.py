"""Read-only R20 native evidence auditor; never executes/emulates target bytes.

Only subprocess: pinned local r2, no config/plugins/analysis, bounded pDj.
All persistent evidence is created separately through native apply_patch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BIN = ROOT / "tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON = ROOT / "tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
PYTHON = Path(r"C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe")
BASE = 0x8000
PINNED = {
    "runtime": "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc",
    "canonical": "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8",
    "r2": "cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58",
    "python": "adccb8817dc234c555a7cd465fd0f99b05e0238a395c3778a89c3e55e8a45e2f",
}
GROUPS = {
    "core": [
        ("interval", 0x16F4A, 0x17024, "full_function"),
        ("post_event1", 0x17024, 0x17048, "full_function"),
        ("enable", 0x17048, 0x170E2, "full_function"),
        ("task_handler", 0x170E2, 0x17176, "full_function"),
        ("task_init", 0x17176, 0x171C2, "full_function"),
    ],
    "helpers": [
        ("enable_admission_byte", 0x81AA, 0x81B0, "full_function"),
        ("enable_reader", 0x843A, 0x8440, "full_function"),
        ("clear_BFB4", 0x1049A, 0x104AE, "full_function"),
        ("feedback_selector", 0x9770, 0x977C, "full_function"),
        ("callback_cancel", 0x908E, 0x9102, "full_function"),
        ("callback_schedule", 0x9102, 0x922E, "full_function"),
        ("feedback_pattern_frontier", 0x9432, 0x94CC, "full_function"),
        ("channel_gate", 0x8214, 0x823E, "full_function"),
        ("mode_reader", 0x8294, 0x829E, "full_function"),
        ("priority_reader", 0x9EDC, 0x9EE2, "full_function"),
        ("observation_reader", 0xAB12, 0xAB1C, "full_function"),
    ],
    "windows": [
        ("A1_leaf_only", 0x14704, 0x14716, "caller_window"),
        ("gp_and_initializer_copy", 0x183FE, 0x18432, "initializer_window"),
    ],
}

# Slot addresses are native call-site observations, not recovered ROM semantics.
ROM_EDGES = [
    (0x16F4A, 0x16F7E, 0x16F80, 56, "call", "a0 return used by unsigned remainder; argument registers unspecified"),
    (0x16F4A, 0x16FA8, 0x16FBC, 88, "call", "a0=gp365 byte,a1=1,a2=converted interval; return ignored"),
    (0x16F4A, 0x16FC0, 0x16FD4, 88, "tail", "a0=reloaded gp365 byte,a1=4,a2=80"),
    (0x17024, 0x17034, 0x17040, 80, "tail", "a0=gp365 byte,a1=1; a2 unspecified"),
    (0x17048, 0x1708C, 0x17098, 88, "tail", "a0=gp365 byte,a1=2,a2=(cfg7&7)*960000"),
    (0x17048, 0x170AE, 0x170B6, 92, "call", "a0=gp365 byte,a1=2; result ignored"),
    (0x17048, 0x170B8, 0x170C0, 92, "call", "a0=reloaded gp365 byte,a1=1; result ignored"),
    (0x17176, 0x1717E, 0x1718A, 72, "call", "a0=&gp364,a1=0,a2=1; result ignored"),
    (0x17176, 0x1718C, 0x17198, 128, "call", "a0=callback170E2; low8(return) stored gp365"),
    (0x908E, 0x90BA, 0x90BC, 104, "call", "a0=old nonzero slot opaque; result ignored"),
    (0x908E, 0x90E4, 0x90EC, 92, "tail", "a0=gp174 byte,a1=slot bitmask"),
    (0x9102, 0x9152, 0x915C, 80, "tail", "a0=gp174 byte,a1=slot bitmask; zero-delay first-free path"),
    (0x9102, 0x9190, 0x9192, 104, "call", "a0=old nonzero slot opaque; result ignored"),
    (0x9102, 0x91D4, 0x91DA, 556, "tail", "a0=gp174 byte,a1=bitmask,a2=converted delay; full flag nonzero"),
    (0x9102, 0x920A, 0x920C, 88, "call", "a0=gp174 byte,a1=bitmask,a2=converted delay; return compared with0"),
]


def sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def identity(path: Path) -> dict:
    blob = path.read_bytes()
    return {"path": str(path), "bytes": len(blob), "sha256": sha(blob)}


def guards() -> dict:
    paths = {"runtime": BIN, "canonical": CANON, "r2": R2, "python": PYTHON}
    result = {name: identity(path) for name, path in paths.items()}
    for name, record in result.items():
        assert record["sha256"] == PINNED[name], ("identity mismatch", name)
    return result


def sext(value: int, bits: int) -> int:
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def direct_target(raw: bytes, va: int):
    """Decode only static immediate control-transfer destinations, no execution."""
    w = int.from_bytes(raw, "little")
    if len(raw) == 4 and w & 0x7F == 0x6F:
        imm = ((w >> 31 & 1) << 20) | ((w >> 12 & 255) << 12)
        imm |= ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
        return (va + sext(imm, 21)) & 0xFFFFFFFF
    if len(raw) == 4 and w & 0x7F == 0x63:
        imm = ((w >> 31 & 1) << 12) | ((w >> 7 & 1) << 11)
        imm |= ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
        return (va + sext(imm, 13)) & 0xFFFFFFFF
    if len(raw) == 2 and w & 3 == 1:
        fun = w >> 13
        if fun in (1, 5):
            imm = ((w >> 12 & 1) << 11) | ((w >> 11 & 1) << 4)
            imm |= ((w >> 9 & 3) << 8) | ((w >> 8 & 1) << 10)
            imm |= ((w >> 7 & 1) << 6) | ((w >> 6 & 1) << 7)
            imm |= ((w >> 3 & 7) << 1) | ((w >> 2 & 1) << 5)
            return (va + sext(imm, 12)) & 0xFFFFFFFF
        if fun in (6, 7):
            imm = ((w >> 12 & 1) << 8) | ((w >> 10 & 3) << 3)
            imm |= ((w >> 5 & 3) << 6) | ((w >> 3 & 3) << 1)
            imm |= ((w >> 2 & 1) << 5)
            return (va + sext(imm, 9)) & 0xFFFFFFFF
    return None


def command(start: int, end: int) -> list[str]:
    return [str(R2), "-N", "-q", "-n", "-a", "riscv", "-b", "32", "-m", "0x8000",
            "-c", f"pDj {end-start} @ {start};q", str(BIN)]


def one_span(spec: tuple, canonical: list, blob: bytes) -> dict:
    name, start, end, kind = spec
    prior = [r for r in canonical if start <= r["addr"] < end]
    assert prior and prior[0]["addr"] == start
    assert prior[-1]["addr"] + prior[-1]["size"] == end
    proc = subprocess.run(command(start, end), capture_output=True, text=True,
                          encoding="utf-8", errors="strict", timeout=30, check=True)
    fresh = json.loads(proc.stdout)
    assert len(fresh) == len(prior), (name, "instruction count")
    rows = []
    direct_count = 0
    for old, new in zip(prior, fresh):
        for field in ("addr", "size", "bytes", "opcode"):
            assert old[field] == new[field], (name, old["addr"], field)
        va = old["addr"]
        raw = blob[va-BASE:va-BASE+old["size"]]
        assert raw.hex() == old["bytes"]
        target = direct_target(raw, va)
        if target is not None:
            direct_count += 1
            assert old.get("jump") == target == new.get("jump"), (name, va, target)
        row = {"va": hex(va), "file_offset": hex(va-BASE), "size": old["size"],
               "bytes": old["bytes"], "opcode": old["opcode"], "type": old["type"]}
        if "jump" in old:
            row["direct_target"] = hex(old["jump"])
        rows.append(row)
    # A complete selected body contains every conditional destination internally.
    if kind == "full_function":
        assert all(start <= r["jump"] < end for r in prior if r["type"] == "cjmp")
    return {"name": name, "coverage_kind": kind, "start_va": hex(start), "end_va_exclusive": hex(end),
            "byte_count": end-start, "instruction_count": len(rows),
            "span_sha256": sha(blob[start-BASE:end-BASE]),
            "r2_command": command(start, end), "r2_stderr": proc.stderr,
            "canonical_and_fresh_r2_match": True, "original_bytes_match": True,
            "independently_decoded_direct_targets": direct_count, "instructions": rows}


def emit_group(group: str) -> dict:
    before = guards()
    canonical = json.loads(CANON.read_text(encoding="utf-8-sig"))
    blob = BIN.read_bytes()
    scopes = [one_span(s, canonical, blob) for s in GROUPS[group]]
    after = guards()
    assert before == after
    result = {"schema": "tsl9-r20-native-core-evidence-v1", "group": group,
            "evidence_type": "local_static_disassembly_not_execution", "inputs_before": before,
            "inputs_after": after, "input_tool_guards_unchanged": True,
            "full_functions": sum(s[3] == "full_function" for s in GROUPS[group]),
            "caller_windows": sum(s[3] == "caller_window" for s in GROUPS[group]),
            "initializer_windows": sum(s[3] == "initializer_window" for s in GROUPS[group]),
            "instruction_count": sum(s["instruction_count"] for s in scopes),
            "scopes": scopes}
    if group == "windows":
        # GP copy source is 0x1A7E0; copied word at +84 initializes GP+84.
        va = 0x1A834
        raw = blob[va-BASE:va-BASE+4]
        assert raw.hex() == "98c20020"
        result["data_slices"] = [{"purpose": "initial config pointer word",
                                  "va": hex(va), "file_offset": hex(va-BASE),
                                  "bytes": raw.hex(), "u32le": hex(int.from_bytes(raw, "little")),
                                  "sha256": sha(raw), "size": 4}]
    return result


def callgraph() -> dict:
    before = guards()
    canonical = json.loads(CANON.read_text(encoding="utf-8-sig"))
    by_va = {r["addr"]: r for r in canonical}
    nodes = []
    edges = []
    for specs in GROUPS.values():
        for name, start, end, kind in specs:
            nodes.append({"entry": hex(start), "end_exclusive": hex(end), "name": name, "coverage_kind": kind})
            for row in canonical:
                target = row.get("jump")
                if not start <= row["addr"] < end or target is None:
                    continue
                if row["type"] == "call" or (row["type"] == "jmp" and not start <= target < end):
                    edges.append({"caller": hex(start), "callsite": hex(row["addr"]),
                                  "target": hex(target), "kind": "direct_" + row["type"],
                                  "opcode": row["opcode"], "bytes": row["bytes"]})
    indirect = []
    for caller, load, site, slot, kind, args in ROM_EDGES:
        assert by_va[load]["type"] == "load" and by_va[site]["type"] in ("ucall", "rjmp")
        indirect.append({"caller": hex(caller), "loadsite": hex(load), "callsite": hex(site),
                         "pointer_slot": hex(0x40000 + slot), "offset_decimal": slot,
                         "kind": "indirect_ROM_" + kind, "set_registers_or_return": args,
                         "load_opcode": by_va[load]["opcode"], "transfer_opcode": by_va[site]["opcode"]})
    after = guards()
    assert before == after
    return {"schema": "tsl9-r20-native-core-callgraph-v1", "inputs_before": before, "inputs_after": after,
            "nodes": nodes, "direct_edges": edges, "indirect_edges": indirect,
            "callback_pointer_references": [
                {"site": "0x17190", "pointer": "0x170e2", "consumer": "ROM+128"},
                {"site": "0x170c8", "pointer": "0x13b5c", "consumer": "0x9102"},
                {"site": "0x104a2", "pointer": "0x1049a", "consumer": "0x908e"}],
            "unexpanded_frontier": ["0xa212", "0x13b5c", "0x93ee", "0x9388", "ROM implementation"],
            "limits": "Selected full bodies and two windows; direct edge presence is not whole-program reachability or dependency closure."}


def verify() -> dict:
    before = guards()
    artifacts = []
    total_ins = total_bytes = full = callers = init = targets = 0
    for group in GROUPS:
        path = HERE / f"evidence-{group}.json"
        saved = json.loads(path.read_text(encoding="utf-8-sig"))
        fresh = emit_group(group)
        assert saved == fresh, (group, "saved evidence mismatch")
        artifacts.append(identity(path))
        total_ins += saved["instruction_count"]
        full += saved["full_functions"]
        callers += saved["caller_windows"]
        init += saved["initializer_windows"]
        total_bytes += sum(s["byte_count"] for s in saved["scopes"])
        targets += sum(s["independently_decoded_direct_targets"] for s in saved["scopes"])
    graph_path = HERE / "callgraph.json"
    assert json.loads(graph_path.read_text(encoding="utf-8-sig")) == callgraph()
    artifacts.append(identity(graph_path))
    contracts_path = HERE / "contracts.json"
    contracts = json.loads(contracts_path.read_text(encoding="utf-8-sig"))
    assert contracts["runtime_sha256"] == PINNED["runtime"]
    selected_vas = {r["addr"] for r in json.loads(CANON.read_text(encoding="utf-8-sig"))
                    if any(a <= r["addr"] < b for specs in GROUPS.values() for _, a, b, _ in specs)}
    for row in contracts["functions"] + contracts["memory"] + [contracts["A1_window"]]:
        for anchor in row.get("anchors", row.get("evidence", [])):
            assert int(anchor, 16) in selected_vas, ("contract anchor outside selected evidence", anchor)
    artifacts.append(identity(contracts_path))
    after = guards()
    assert before == after
    return {"schema": "tsl9-r20-native-core-verification-v1", "pass": True,
            "scope": "read-only local byte, canonical, fresh r2 and direct-immediate-target audit",
            "not_verified": ["original execution", "ROM implementation", "hardware", "vehicle effect", "real time"],
            "inputs_before": before, "inputs_after": after,
            "input_tool_guards_unchanged": True, "auditor": identity(Path(__file__)),
            "artifacts": artifacts, "full_functions": full, "caller_windows": callers,
            "initializer_windows": init, "selected_bytes": total_bytes,
            "instruction_records": total_ins, "distinct_instruction_vas": total_ins,
            "independently_decoded_direct_targets": targets,
            "r2_version": subprocess.run([str(R2), "-v"], capture_output=True, text=True,
                                         timeout=10, check=True).stdout.strip()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--emit", choices=tuple(GROUPS))
    action.add_argument("--verify", action="store_true")
    action.add_argument("--emit-callgraph", action="store_true")
    options = parser.parse_args()
    result = emit_group(options.emit) if options.emit else callgraph() if options.emit_callgraph else verify()
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
