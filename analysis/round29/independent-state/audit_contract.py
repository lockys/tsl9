"""Read-only R29 state/table audit; no original image execution or emulation."""
import hashlib
import json
import pathlib
import struct
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[4]
BIN = ROOT / "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON = ROOT / "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
DELIVERED = pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\experiments\tsl9-contract-model\src")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    guarded = (BIN, CANON, R2, DELIVERED / "ble_transport.c", DELIVERED / "ble_transport.h", pathlib.Path(__file__).resolve())
    before = {str(path): digest(path) for path in guarded}
    assert before[str(BIN)] == "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert before[str(CANON)] == "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    raw = BIN.read_bytes()
    table = raw[0x19A78 - 0x8000:0x19A84 - 0x8000]
    assert struct.unpack("<3I", table) == (0x8A3C, 0, 0x8778)
    all_ops = json.loads(CANON.read_text(encoding="utf-8-sig"))
    ranges = ((0x8A3C, 0x8B2E), (0x85C0, 0x85E2), (0x13C22, 0x13CAC), (0x8A22, 0x8A3C))
    expected = [[op for op in all_ops if start <= op["addr"] < end] for start, end in ranges]
    assert [len(ops) for ops in expected] == [83, 12, 47, 8]
    command = ";".join("pdj %d @ 0x%x" % (len(ops), start) for (start, _), ops in zip(ranges, expected)) + ";pxj 12 @ 0x19a78"
    result = subprocess.run([str(R2), "-N", "-q", "-a", "riscv", "-b", "32", "-m", "0x8000", "-c", command, str(BIN)], capture_output=True, text=True, encoding="utf-8", check=True, timeout=30)
    decoder = json.JSONDecoder()
    output = result.stdout.strip()
    actual = []
    while output:
        value, count = decoder.raw_decode(output)
        actual.append(value)
        output = output[count:].lstrip()
    assert len(actual) == 5 and bytes(actual[4]) == table
    rows = []
    for (start, end), left_ops, right_ops in zip(ranges, expected, actual[:4]):
        assert len(left_ops) == len(right_ops)
        for left, right in zip(left_ops, right_ops):
            for key in ("addr", "size", "bytes", "opcode", "type"):
                assert left.get(key) == right.get(key), (hex(left["addr"]), key)
            assert raw[left["addr"] - 0x8000:left["addr"] - 0x8000 + left["size"]].hex() == left["bytes"]
        rows.append({"start": hex(start), "end_exclusive": hex(end), "instruction_count": len(left_ops), "canonical_matches_fresh_r2": True, "bytes_match_binary": True})
    direct = sorted({op["jump"] for op in expected[0] if op.get("type") == "call" and "jump" in op})
    assert direct == [0x85C0, 0x13C22]
    after = {str(path): digest(path) for path in guarded}
    assert before == after
    print(json.dumps({"schema": "R29-independent-state-static-audit", "pass": True, "ranges": rows, "instruction_count": sum(len(ops) for ops in expected), "state_instruction_count": 83, "state_direct_targets": [hex(va) for va in direct], "state_indirect_rom_slots": [380, 80, 216], "flag_helper_rom_slot": 372, "table": {"address": "0x19a78", "observed_bytes": 12, "words_le": ["0x8a3c", "0x0", "0x8778"], "fresh_r2_bytes_match": True, "complete_size_proven": False, "prototype_proven": False}, "source_tool_sha256": before, "guards_unchanged": True, "network": False, "original_executed": False, "emulation": False, "hardware": False, "device_abi_verified": False}, indent=2))


if __name__ == "__main__":
    main()
