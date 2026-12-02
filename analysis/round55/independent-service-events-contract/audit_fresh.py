"""Seven exact static original ranges; no data or downstream-body read."""
import json
import subprocess
from pathlib import Path
from elf_service_events import HERE, retained_ops, sha

ROOT = HERE.parents[3]
BIN = ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON = ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")


def main():
    guards = [BIN, CANON, R2, Path(__file__), HERE/"elf_service_events.py",
              HERE/"candidate-evidence.json", HERE/"helpers-extended-evidence.json",
              HERE/"plan-reconciliation.json"]
    before = {str(p): sha(p) for p in guards}
    assert before[str(BIN)] == "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert before[str(CANON)] == "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    scopes = json.loads((HERE/"classification-evidence.json").read_text())["complete_functions"]
    canonical, bodies, commands = retained_ops(), [], []
    for scope in scopes:
        lo, hi = int(scope["start"], 16), int(scope["end_exclusive"], 16)
        argv = [str(R2), "-N", "-q", "-a", "riscv", "-b", "32", "-m", "0x8000",
                "-c", f"pDj {hi-lo} @ {lo}", str(BIN)]
        result = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
        fresh = json.loads(result.stdout)
        want = [canonical[a] for a in sorted(canonical) if lo <= a < hi]
        assert len(fresh) == len(want) == scope["instructions"]
        assert fresh[0]["addr"] == lo and fresh[-1]["addr"]+fresh[-1]["size"] == hi
        assert all(a["addr"]+a["size"] == b["addr"] for a,b in zip(fresh, fresh[1:]))
        with BIN.open("rb") as f:
            f.seek(lo-0x8000)
            original = f.read(hi-lo)
        assert b"".join(bytes.fromhex(o["bytes"]) for o in fresh) == original
        for x,y in zip(fresh,want):
            assert all(x[k] == y[k] for k in ("addr", "size", "bytes", "opcode", "type"))
        bodies.append({**scope, "fresh_raw_canonical_all_fields_match": True,
                       "raw_hex": original.hex(), "body": want})
        commands.append({"argv": argv, "exit": result.returncode,
                         "stdout_sha256": __import__("hashlib").sha256(result.stdout.encode()).hexdigest(),
                         "stderr_sha256": __import__("hashlib").sha256(result.stderr.encode()).hexdigest()})
    assert before == {str(p): sha(p) for p in guards}
    print(json.dumps({"schema": "r55-independent-seven-scope-fresh-static-v1", "pass": True,
                      "guards": before, "guards_unchanged": True, "bodies": bodies,
                      "instructions": 352, "code_bytes": 992, "commands": commands,
                      "engine_calls": 7, "original_data_contents_read": False,
                      "downstream_body_read": False, "target_executed": False,
                      "emulation": False, "network": False, "hardware": False}, indent=2))


if __name__ == "__main__":
    main()
