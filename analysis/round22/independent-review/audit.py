"""Read-only R22 auditor. Static file reads and bounded r2 pDj only; stdout results."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUNTIME = ROOT / "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANONICAL = ROOT / "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
BASE = 0x8000
EXPECTED = {
    "runtime": "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc",
    "canonical": "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8",
}
RANGES = [
    ("core-enable-task-init", 0x17048, 0x171C2),
    ("report-cancel-callback", 0x171C2, 0x173BC),
    ("event-producer", 0xEA36, 0xEB32),
    ("ac72-event-selector", 0xAC72, 0xACE2),
    ("config-copy-witness", 0x14124, 0x1415C),
    ("b0-prefix-witness", 0x135D4, 0x13690),
    ("event-table-complete", 0x1651A, 0x165CC),
    ("report-registration-and-callback", 0x173BC, 0x1754A),
    ("startup-gp", 0x183FE, 0x18406),
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    raw = RUNTIME.read_bytes()
    canonical_bytes = CANONICAL.read_bytes()
    actual_hashes = {"runtime": sha(raw), "canonical": sha(canonical_bytes)}
    assert actual_hashes == EXPECTED, actual_hashes
    assert len(raw) == 76800
    canonical = json.loads(canonical_bytes)
    indexed = {o["addr"]: o for o in canonical}
    rows = []
    for name, start, end in RANGES:
        command = f"pDj {end-start} @ {start};q"
        proc = subprocess.run(
            [str(R2), "-N", "-q", "-n", "-a", "riscv", "-b", "32", "-m", "0x8000", "-c", command, str(RUNTIME)],
            capture_output=True, text=True, encoding="utf-8", timeout=30, check=True,
        )
        decoded = json.loads(proc.stdout)
        cursor = start
        for op in decoded:
            assert op["addr"] == cursor, (name, cursor, op["addr"])
            size = op["size"]
            observed = raw[cursor-BASE:cursor-BASE+size].hex()
            assert op["bytes"] == observed, (name, hex(cursor), "r2_raw_mismatch")
            old = indexed.get(cursor)
            assert old and old["bytes"] == observed and old["size"] == size, (name, hex(cursor), "canonical_byte_mismatch")
            assert old.get("opcode") == op.get("opcode"), (name, hex(cursor), "canonical_opcode_mismatch")
            cursor += size
        assert cursor == end, (name, hex(cursor), hex(end))
        row = {
            "id": name,
            "start": hex(start),
            "end_exclusive": hex(end),
            "size": end-start,
            "sha256": sha(raw[start-BASE:end-BASE]),
            "instructions": len(decoded),
            "raw_byte_binding": True,
            "canonical_exact_match": True,
            "fresh_r2_readonly": True,
            "r2_stderr": proc.stderr.strip(),
            "scope": "complete named span; a witness span is not a complete callee or subsystem",
        }
        if "--assembly" in sys.argv:
            row["assembly"] = [{"va":hex(o["addr"]),"bytes":o["bytes"],"opcode":o.get("opcode",o["type"])} for o in decoded]
        rows.append(row)
    print(json.dumps({
        "status":"pass",
        "source_hashes":actual_hashes,
        "runtime_size":len(raw),
        "runtime_base":hex(BASE),
        "runtime_end_exclusive":hex(BASE+len(raw)),
        "ranges":rows,
        "target_executed":False,
        "emulation":False,
        "hardware":False,
        "network":False,
        "writes":False,
        "completion_claim":False,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
