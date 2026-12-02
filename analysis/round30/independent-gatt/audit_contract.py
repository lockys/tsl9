"""Read-only R30 GATT callback audit; dispatch and secret ranges excluded."""
import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[4]
BIN = ROOT / "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON = ROOT / "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
DELIVERED = pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    guarded = (BIN, CANON, R2, DELIVERED, pathlib.Path(__file__).resolve())
    before = {str(path): digest(path) for path in guarded}
    assert before[str(BIN)] == "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert before[str(CANON)] == "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    ops = json.loads(CANON.read_text(encoding="utf-8-sig"))
    ranges = ((0x8B2E, 0x8CFA), (0x81B0, 0x81CA))
    selected = [[op for op in ops if start <= op["addr"] < end] for start, end in ranges]
    assert [len(items) for items in selected] == [153, 11]
    command = ";".join("pdj %d @ 0x%x" % (len(items), start) for (start, _), items in zip(ranges, selected))
    result = subprocess.run([str(R2), "-N", "-q", "-a", "riscv", "-b", "32", "-m", "0x8000", "-c", command, str(BIN)], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    raw_output = result.stdout.strip()
    decoder = json.JSONDecoder()
    actual = []
    while raw_output:
        value, count = decoder.raw_decode(raw_output)
        actual.append(value)
        raw_output = raw_output[count:].lstrip()
    assert len(actual) == 2
    image = BIN.read_bytes()
    rows = []
    for (start, end), left_ops, right_ops in zip(ranges, selected, actual):
        assert len(left_ops) == len(right_ops)
        for left, right in zip(left_ops, right_ops):
            for key in ("addr", "size", "bytes", "opcode", "type"):
                assert left.get(key) == right.get(key), (hex(left["addr"]), key)
            assert image[left["addr"] - 0x8000:left["addr"] - 0x8000 + left["size"]].hex() == left["bytes"]
        rows.append({"start": hex(start), "end_exclusive": hex(end), "instruction_count": len(left_ops), "canonical_matches_fresh_r2": True, "bytes_match_binary": True})
    direct = sorted({op["jump"] for op in selected[0] if op.get("type") == "call" and "jump" in op})
    assert direct == [0x81B0, 0x13E6A]
    after = {str(path): digest(path) for path in guarded}
    assert before == after
    print(json.dumps({"schema": "R30-independent-gatt-static-audit", "pass": True, "ranges": rows, "gatt_instruction_count": 153, "clock_instruction_count": 11, "total_instructions": 164, "direct_targets": [hex(va) for va in direct], "clock_rom_slot": 124, "ccc_tail_rom_slot": 324, "dispatch_target": "0x13e6a", "dispatch_body_inspected": False, "secret_constant_ranges_inspected": False, "source_tool_sha256": before, "guards_unchanged": True, "network": False, "original_executed": False, "emulation": False, "hardware": False, "device_abi_verified": False}, indent=2))


if __name__ == "__main__":
    main()
