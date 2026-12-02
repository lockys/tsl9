"""Fresh read-only 8CFA instruction audit. Never runs or emulates the sample."""
import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[4]
BIN = ROOT / "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON = ROOT / "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
DELIVERED = pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\experiments\tsl9-contract-model\src\ram_bridge.c")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    guarded = (BIN, CANON, R2, DELIVERED, pathlib.Path(__file__).resolve())
    before = {str(path): digest(path) for path in guarded}
    assert before[str(BIN)] == "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert before[str(CANON)] == "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    all_ops = json.loads(CANON.read_text(encoding="utf-8-sig"))
    expected = [op for op in all_ops if 0x8CFA <= op["addr"] < 0x8E12]
    assert len(expected) == 96
    run = subprocess.run([str(R2), "-N", "-q", "-a", "riscv", "-b", "32", "-m", "0x8000", "-c", "pdj 96 @ 0x8cfa", str(BIN)], capture_output=True, text=True, encoding="utf-8", check=True, timeout=30)
    actual = json.loads(run.stdout)
    assert len(actual) == len(expected)
    raw = BIN.read_bytes()
    for left, right in zip(expected, actual):
        for key in ("addr", "size", "bytes", "opcode", "type"):
            assert left.get(key) == right.get(key), (hex(left["addr"]), key)
        assert raw[left["addr"] - 0x8000:left["addr"] - 0x8000 + left["size"]].hex() == left["bytes"]
    after = {str(path): digest(path) for path in guarded}
    assert before == after
    version = subprocess.run([str(R2), "-v"], capture_output=True, text=True, encoding="utf-8", check=True, timeout=15).stdout.splitlines()[0]
    sites = {"slot0_handle_read": 0x8D0E, "slot0_query": 0x8D32, "slot1_handle_read": 0x8D3A, "slot1_query": 0x8D58, "magic_halfword": 0x8D90, "length_low_byte": 0x8D94, "length_high_byte": 0x8D9E, "command_byte": 0x8DA4, "source_byte": 0x8DFA, "payload_byte": 0x8E06, "checksum_byte": 0x8DBA, "queued_length_halfword": 0x8DD6, "queued_offset_halfword": 0x8DDA, "live_task_byte": 0x8DEE, "post_tailcall": 0x8DF4}
    assert all(any(op["addr"] == va for op in expected) for va in sites.values())
    print(json.dumps({"schema": "R28-independent-builder-static-audit", "pass": True, "start": "0x8cfa", "end_exclusive": "0x8e12", "instruction_count": len(expected), "canonical_matches_fresh_r2": True, "instruction_bytes_match_binary": True, "direct_call_targets": [], "indirect_rom_slots": [316, 80], "sites": {key: hex(value) for key, value in sites.items()}, "tool_version": version, "source_tool_sha256": before, "guards_unchanged": True, "network": False, "original_executed": False, "emulation": False, "hardware": False, "device_abi_verified": False}, indent=2))


if __name__ == "__main__":
    main()
