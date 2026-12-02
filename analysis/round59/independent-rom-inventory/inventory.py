"""Offline public-reference inventory. Does not read any target firmware."""
import hashlib
import json
import subprocess
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/fifty-ninth-round/independent-rom-inventory")
ROM = Path("apk-analysis/tsl9-function-hardware/ninth-round/rom")
HW = Path("apk-analysis/tsl9-function-hardware/hardware")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def identity(p):
    b = p.read_bytes()
    return {"path": p.as_posix(), "bytes": len(b), "sha256": sha(b)}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def sxt(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def jal(pc, raw):
    w = int.from_bytes(raw, "little")
    if len(raw) != 4 or w & 127 != 0x6f:
        return {"decoded": False, "reason": "not RV32 JAL"}
    imm = ((w >> 31) << 20) | (((w >> 21) & 1023) << 1)
    imm |= (((w >> 20) & 1) << 11) | (((w >> 12) & 255) << 12)
    return {"decoded": True, "instruction": "JAL", "rd": (w >> 7) & 31,
            "signed_immediate": sxt(imm, 21), "destination": (pc + sxt(imm, 21)) & 0xffffffff}


def main():
    command = ["rg", "--files", "--hidden", "--no-ignore"]
    for glob in ("!**/model-root/**", "!**/native/**", "!**/build/**", "!**/red-baseline/**",
                 "!**/red-input/**", "!**/green-input/**", "!**/red-snapshot/**",
                 "!**/alias-red-snapshot/**", "!**/independent-*/**",
                 "*.hex", "*.a", "*.elf", "*.bin", "*wch*rom*", "*official*hex*"):
        command.extend(("-g", glob))
    command.append("apk-analysis/tsl9-function-hardware")
    scan = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8")
    filenames = sorted(s.replace("\\", "/") for s in scan.stdout.splitlines())
    assert not any(p.lower().endswith((".hex", ".a", ".elf", ".bin")) for p in filenames), "new raw candidate requires separate bounded review"
    hp = ROM / "official-hex.json"
    data = load(hp)
    mem = {}
    seen = 0
    mismatches = []
    fragments = []

    def add(kind, address, hextext, note):
        nonlocal seen
        raw = bytes.fromhex(hextext)
        seen += len(raw)
        fragments.append({"kind": kind, "address": hex(address), "bytes": len(raw),
                          "sha256": sha(raw), "note": note})
        for i, value in enumerate(raw):
            a = address + i
            if a in mem and mem[a] != value:
                mismatches.append(hex(a))
            mem[a] = value

    for row in data["table"]:
        addr = int(row["address"], 0)
        value = int(row["word"], 0)
        assert int.from_bytes(bytes.fromhex(row["raw_le32"]), "little") == value
        assert addr == 0x40000 + row["offset"]
        add("pointer-word", addr, row["raw_le32"], "Retained public ROM header/table bytes, not executable by classification.")
        if row["entry_bytes_16"] is not None:
            assert len(bytes.fromhex(row["entry_bytes_16"])) == 16
            add("entry-prefix", value, row["entry_bytes_16"],
                "16 bytes at declared target; may be code or data. No complete-function claim.")
    reset = data["reset_entry"]
    reset_pc = int(reset["address"], 0)
    reset_raw = bytes.fromhex(reset["raw_16"])
    add("reset-prefix", reset_pc, reset["raw_16"], "Only the first instruction is decoded here; remaining bytes include header data.")
    marker = data["version_marker"]
    marker_raw = bytes.fromhex(marker["raw_hex"])
    assert marker_raw.decode("ascii") == marker["ascii"]
    add("version-marker", int(marker["address"], 0), marker["raw_hex"], "Public version text; not physical target ROM identity.")
    assert not mismatches
    jump = jal(reset_pc, reset_raw[:4])
    assert jump["decoded"] and jump["rd"] == 0
    destination = jump["destination"]
    jump["destination_hex"] = hex(destination)
    jump["destination_first_4_bytes_retained"] = all(destination + i in mem for i in range(4))
    jump["instruction_bytes_sha256"] = sha(reset_raw[:4])
    # Decoder sanity cases are authored metadata/byte checks, never target execution.
    cases = [jal(0x1000, bytes.fromhex("6f000000"))["destination"] == 0x1000,
             jal(0x1000, bytes.fromhex("ef000000"))["rd"] == 1,
             not jal(0x1000, bytes.fromhex("13000000"))["decoded"]]
    assert all(cases)
    spans = []
    for a in sorted(mem):
        if not spans or a != spans[-1][1]:
            spans.append([a, a + 1])
        else:
            spans[-1][1] += 1
    metadata = load(ROM / "official-metadata.json")
    tree = metadata["exact_revision_library_tree"]
    producer = (ROM / "public-source.py").read_text(encoding="utf-8-sig").splitlines()
    producer_ranges = [(1, 4), (77, 82), (129, 182)]
    producer_rows = [{"line": n, "text": producer[n - 1]} for lo, hi in producer_ranges for n in range(lo, hi + 1)]
    examples = load(ROM / "official-examples.json")
    public_sources = []
    for source in examples["sources"]:
        selected = []
        if source["url"].endswith("/MCU.c"):
            selected = [r for r in source["numbered_lines"] if 75 <= r["line"] <= 91 or 147 <= r["line"] <= 160]
        elif source["url"].endswith("/ble_task_scheduler.S"):
            selected = [r for r in source["numbered_lines"] if r["line"] == 5 or 90 <= r["line"] <= 92]
        public_sources.append({"url": source["url"], "revision": source["revision"],
            "declared_original_bytes": source["bytes"], "declared_original_raw_sha256": source["raw_sha256"],
            "retained_lines": len(source["numbered_lines"]), "selected_provider_lines": selected})
    inputs = [hp, ROM / "official-metadata.json", ROM / "official-header.json",
              ROM / "official-examples.json", ROM / "public-source.py", HW / "wchble_rom.h"]
    out = {"kind": "R59-local-public-ROM-reference-inventory", "network": False,
        "target_firmware_reads": False, "target_execution_or_emulation": False,
        "filename_inventory": {"command": command, "matches": filenames,
            "scope_limit": "Only the named workspace subtree, with duplicated model/build/worker snapshots excluded; archive members and other disks not inspected."},
        "inputs": [identity(p) for p in inputs],
        "full_source_metadata_only": {"hex": data["source"], "library_tree": tree,
            "prior_parse_statistics": {k: data[k] for k in ("records", "checksum_failures", "overlap_mismatches", "mapped_bytes")},
            "prior_span_count": len(data["spans"]), "prior_span_metadata_byte_sum": sum(s["bytes"] for s in data["spans"]),
            "limit": "The full HEX stream, span bytes and archive are not retained here. Their checksums/statistics cannot be recomputed from selected fragments."},
        "actual_retained_selected_bytes": {"table_rows": len(data["table"]),
            "entry_prefix_rows": sum(r["entry_bytes_16"] is not None for r in data["table"]),
            "sum_with_repetition": seen, "unique_addressed_bytes": len(mem),
            "overlap_mismatches": mismatches, "fragments": fragments,
            "merged_ranges": [{"start": hex(a), "end_exclusive": hex(b), "bytes": b-a} for a,b in spans],
            "classification_limit": "Pointer words, version text and short target prefixes coexist. Unique retained bytes are not a count of executable code or complete functions."},
        "reset_first_instruction": jump,
        "public_version_marker": marker["ascii"], "physical_binding_limit": data["binding_limit"],
        "public_source_mechanism": public_sources,
        "prior_producer_identity": identity(ROM / "public-source.py"), "prior_producer_selected_lines": producer_rows,
        "host_decoder_sanity": {"cases": len(cases), "failed": 0,
            "scope": "JAL opcode/rd/immediate arithmetic only, no execution"},
        "RAMJT_population_conclusion": {"established": False,
            "reasons": ["No full local ROM image/archive found within the bounded filename inventory.",
                "Retained reset-prefix JAL destination bytes are not retained, so handoff initializer cannot be followed.",
                "Public header RAMJT macros and HAL RAM8-to-cache assignment consume pointers; they do not establish all RAM0/4/8 writers.",
                "Candidate public library version is not established as the physical TSL9 ROM."]}}
    assert not jump["destination_first_4_bytes_retained"]
    output = OWN / "inventory-evidence.json"
    output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": identity(output), "filename_matches": filenames,
        "unique_retained_bytes": len(mem), "fragments": len(fragments),
        "entry_prefixes": out["actual_retained_selected_bytes"]["entry_prefix_rows"],
        "reset_jump": jump, "decoder_cases": len(cases)}))


if __name__ == "__main__":
    main()
