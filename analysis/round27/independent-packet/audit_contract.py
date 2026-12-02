"""Read-only R27 selected-range fresh disassembly audit; never executes sample."""
import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[4]
BIN = ROOT / "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON = ROOT / "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    before = {str(p): digest(p) for p in (BIN, CANON)}
    assert before[str(BIN)] == "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert before[str(CANON)] == "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    all_ops = json.loads(CANON.read_text(encoding="utf-8-sig"))
    body = [op for op in all_ops if 0x13160 <= op["addr"] < 0x133FA]
    targets = sorted({op["jump"] for op in body if op.get("type") == "call" and "jump" in op})
    assert len(targets) == 24
    ranges = [(0x13160, 0x133FA)]
    explicit = {0x9D9E: 0x9DC0, 0x9298: 0x92D0, 0x8CFA: 0x8E12}
    for start in targets:
        if start in explicit:
            end = explicit[start]
        else:
            ops = [op for op in all_ops if start <= op["addr"] < start + 128]
            ret = next(op for op in ops if op["opcode"] == "ret")
            end = ret["addr"] + ret["size"]
        ranges.append((start, end))
    command = ";".join("pdj %d @ 0x%x" % (sum(start <= op["addr"] < end for op in all_ops), start) for start, end in ranges)
    run = subprocess.run([str(R2), "-N", "-q", "-a", "riscv", "-b", "32", "-m", "0x8000", "-c", command, str(BIN)], check=True, text=True, capture_output=True, encoding="utf-8")
    decoder = json.JSONDecoder()
    raw = run.stdout.strip()
    fresh = []
    while raw:
        value, count = decoder.raw_decode(raw)
        fresh.append(value)
        raw = raw[count:].lstrip()
    assert len(fresh) == len(ranges)
    data = BIN.read_bytes()
    result = []
    for (start, end), actual in zip(ranges, fresh):
        expected = [op for op in all_ops if start <= op["addr"] < end]
        assert len(actual) == len(expected)
        for left, right in zip(expected, actual):
            for key in ("addr", "size", "bytes", "opcode", "type"):
                assert left.get(key) == right.get(key), (hex(left["addr"]), key)
            assert data[left["addr"] - 0x8000:left["addr"] - 0x8000 + left["size"]].hex() == left["bytes"]
        result.append({"start": hex(start), "end_exclusive": hex(end), "instruction_count": len(expected), "canonical_matches_fresh": True, "bytes_match_binary": True})
    after = {str(p): digest(p) for p in (BIN, CANON)}
    assert before == after
    print(json.dumps({"schema": "R27-independent-packet-static-audit", "pass": True, "input_sha256": before, "ranges": result, "range_count": len(result), "instruction_count": sum(row["instruction_count"] for row in result), "unique_instruction_count": len({op["addr"] for start, end in ranges for op in all_ops if start <= op["addr"] < end}), "direct_targets": [hex(va) for va in targets], "inputs_unchanged": True, "network": False, "sample_executed": False, "emulation": False, "hardware": False}, indent=2))


if __name__ == "__main__":
    main()
