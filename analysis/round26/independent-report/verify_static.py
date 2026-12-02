"""Read-only fixed-input report-function audit; never execute firmware."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
PAYLOAD = ROOT / "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANONICAL = ROOT / "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = Path("C:/Users/locky/Tools/radare2/bin/r2.exe")
RANGES = ((0x81B0, 0x81CA), (0x13156, 0x13160), (0x13160, 0x133FA),
          (0x133FA, 0x13474), (0x13B5C, 0x13BE8))


def digest(data):
    return hashlib.sha256(data).hexdigest()


data = PAYLOAD.read_bytes()
raw_canonical = CANONICAL.read_bytes()
assert digest(data) == "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
assert digest(raw_canonical) == "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
canonical = json.loads(raw_canonical)
results = []
for lo, hi in RANGES:
    rows = [x for x in canonical if lo <= x["addr"] < hi]
    args = [str(R2), "-N", "-q", "-a", "riscv", "-b", "32", "-m", "0x8000",
            "-c", f"pdj {len(rows)} @ {lo}", str(PAYLOAD)]
    run = subprocess.run(args, capture_output=True, text=True, check=True)
    fresh = json.loads(run.stdout)
    fields = lambda entries: [(x["addr"], x["size"], x.get("bytes"), x.get("opcode"))
                              for x in entries]
    assert fields(rows) == fields(fresh)
    assert all(data[x["addr"] - 0x8000:x["addr"] - 0x8000 + x["size"]].hex()
               == x.get("bytes") for x in rows)
    direct = [x for x in rows if x.get("type") == "call" and "jump" in x]
    results.append({"start_va": hex(lo), "end_exclusive": hex(hi),
                    "instructions": len(rows), "bytes_sha256": digest(data[lo - 0x8000:hi - 0x8000]),
                    "direct_calls": len(direct), "unique_direct_targets": len({x["jump"] for x in direct}),
                    "fresh_decode_and_payload_bytes_match": True})
print(json.dumps({"schema": "R26-independent-fresh-static-audit", "passed": True,
                  "instructions": sum(x["instructions"] for x in results), "ranges": results,
                  "payload_sha256": digest(data), "canonical_sha256": digest(raw_canonical),
                  "original_executed": False, "original_emulated": False,
                  "network": False, "hardware": False}, separators=(",", ":")))
