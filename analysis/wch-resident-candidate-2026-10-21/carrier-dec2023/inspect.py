"""Reproduce candidate carriers without executing any candidate instruction."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from intel_hex import parse, self_test, sha

HERE = Path(__file__).resolve().parent
SCOPE = HERE.parent
SOURCE_SHA = "11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5"
SOURCE_SIZE = 526184


def serialize(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def derive():
    raw = (SCOPE / "original-dec2023/wchble_rom.hex").read_bytes()
    assert len(raw) == SOURCE_SIZE and sha(raw) == SOURCE_SHA, "source identity drift"
    provenance_bytes = (SCOPE / "original-dec2023/download.json").read_bytes()
    provenance_document = json.loads(provenance_bytes)
    provenance = dict(next(x for x in provenance_document["files"] if x["name"] == "wchble_rom.hex"),
                      repository_commit=provenance_document["repository_commit"])
    assert provenance["sha256"] == SOURCE_SHA and provenance["bytes"] == SOURCE_SIZE
    git_blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    assert git_blob == provenance["git_blob_sha1"], "Git blob identity drift"
    assert sha((HERE / "intel_hex.py").read_bytes()) == "727ec4a519e751f72180381ab9129d58e351affd0bc467a99889f1f14e77e5df", "frozen parser drift"
    result = parse(raw)
    outputs = {}
    segments = []
    holes = []
    previous_end = None
    for start, data in result["segments"]:
        end = start + len(data)
        name = f"REFERENCE-CANDIDATE-ONLY-{start:08X}-{end:08X}.bin"
        outputs[name] = data
        segments.append({"path": name, "start": start, "end_exclusive": end,
                         "bytes": len(data), "sha256": sha(data),
                         "data_record_lines": [r["line"] for r in result["records"]
                                               if r["type"] == 0 and r["data_bytes"]
                                               and start <= r["absolute_start"] < end]})
        if previous_end is not None:
            holes.append({"start": previous_end, "end_exclusive": start, "bytes": start - previous_end,
                          "materialized": False})
        previous_end = end
    def read(address, size):
        for start, data in result["segments"]:
            if start <= address and address + size <= start + len(data):
                return data[address - start:address - start + size]
        raise AssertionError(f"requested view not entirely backed: {address:X}+{size}")
    views = []
    for address, size in ((0x40000, 16), (0x40008, 16), (0x40034, 32)):
        data = read(address, size)
        views.append({"address": address, "bytes": size, "hex": data.hex(), "sha256": sha(data),
                      "LE32_words": [int.from_bytes(data[x:x + 4], "little") for x in range(0, len(data), 4)]})
    marker_pointer = int.from_bytes(read(0x40034, 4), "little")
    marker_window = read(marker_pointer, 64)
    assert b"\0" in marker_window, "version view is not bounded NUL terminated"
    marker_data = marker_window.split(b"\0", 1)[0]
    assert re.fullmatch(rb"CH32V20x_BLE_LIB_V[0-9.]+", marker_data), "unexpected bounded version marker"
    markers = []
    for start, data in result["segments"]:
        for match in re.finditer(rb"CH32V20x_BLE_LIB_V[0-9.]+", data):
            markers.append({"address": start + match.start(), "bytes": len(match[0]),
                            "ASCII": match[0].decode("ascii"), "sha256": sha(match[0])})
    domains = []
    extended = [r for r in result["records"] if r["type"] in (2, 4)]
    for index, row in enumerate(extended):
        next_line = extended[index + 1]["line"] if index + 1 < len(extended) else None
        active = [q for q in result["records"] if q["type"] == 0 and q["line"] > row["line"]
                  and (next_line is None or q["line"] < next_line)]
        domains.append({"extended_record_line": row["line"], "record_type": row["type"],
                        "base": row["base_after"], "next_extended_record_line": next_line,
                        "actual_data_bytes": sum(q["data_bytes"] for q in active),
                        "data_record_count": len(active),
                        "minimum_data_address": min((q["absolute_start"] for q in active), default=None),
                        "maximum_data_end_exclusive": max((q["absolute_end_exclusive"] for q in active), default=None)})
    ledger = {
        "schema": "WCH-reference-candidate-carrier-v1", "passed": True,
        "source": {"path": "../original-dec2023/wchble_rom.hex", "bytes": len(raw), "sha256": sha(raw),
                   "git_blob_sha1": git_blob, "source_url": provenance["source_url"],
                   "repository_commit": provenance["repository_commit"],
                   "provenance_path": "../original-dec2023/download.json", "provenance_sha256": sha(provenance_bytes)},
        "parser_provenance": {"copied_unchanged_from": "../carrier/intel_hex.py",
                              "sha256": "727ec4a519e751f72180381ab9129d58e351affd0bc467a99889f1f14e77e5df",
                              "original_parser_seal_sha256": "3dae961aea12463a0bf222cabc834572fda131f17ad1b5b752ce075adad43775"},
        "record_count": len(result["records"]), "record_type_counts": result["type_counts"],
        "address_domains": domains,
        "data_bytes": sum(x["bytes"] for x in segments), "segments": segments, "holes": holes,
        "start_records": result["starts"], "views": views,
        "version_pointer": {"address": 0x40034, "LE32": marker_pointer,
                            "target_ASCII": marker_data.decode("ascii"), "NUL_terminated": True,
                            "target_bytes_including_NUL": len(marker_data) + 1,
                            "target_hex_including_NUL": (marker_data + b"\0").hex()},
        "version_markers": markers, "parser_tests": self_test(),
        "policy": {"supported_record_types": [0, 1, 2, 3, 4, 5], "checksums_all_verified": True,
                   "overlap_rejected_even_if_identical": True, "fill_bytes_inserted": 0,
                   "start_records_not_load_base_proof": True,
                   "same_type_start_duplicates_rejected": True,
                   "type03_and05_allowed_only_if_same_entry": True,
                   "data_16bit_offset_straddle_rejected": True,
                   "max_source_bytes": 16777216, "max_records": 100000, "max_data_bytes": 16777216},
        "limits": {"official_reference_candidate_only": True, "TSL9_identity_proved": False,
                   "TSL9_ABI_proved": False, "RAM_initialization_proved": False,
                   "hardware_executed": False, "native_providers_changed": False},
        "records": result["records"]}
    outputs["source-map.json"] = serialize(ledger)
    return outputs, ledger


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, ledger = derive()
    if args.write:
        assert not (HERE / "final-audit.json").exists(), "sealed directory is immutable"
        for name, value in outputs.items():
            target = HERE / name
            if target.exists():
                assert target.read_bytes() == value, "refusing to overwrite different evidence: " + name
            else:
                with target.open("xb") as handle:
                    handle.write(value)
    else:
        for name, value in outputs.items():
            assert (HERE / name).read_bytes() == value, "byte-exact replay mismatch: " + name
        seal_path = HERE / "final-audit.json"
        if seal_path.exists():
            seal = json.loads(seal_path.read_bytes())
            assert seal["passed"] and seal["sealed"]
            assert seal["review_sha256"] == sha(outputs["source-map.json"])
            assert len(seal["members"]) == len({r["path"] for r in seal["members"]})
            for row in seal["members"]:
                assert Path(row["path"]).name == row["path"], "unexpected seal member path"
                value = (HERE / row["path"]).read_bytes()
                assert len(value) == row["bytes"] and sha(value) == row["sha256"], row["path"]
    print(json.dumps({"passed": True, "mode": "write" if args.write else "check", "source_sha256": SOURCE_SHA,
                      "records": ledger["record_count"], "data_bytes": ledger["data_bytes"],
                      "segment_count": len(ledger["segments"]), "hole_count": len(ledger["holes"]),
                      "hole_bytes": sum(x["bytes"] for x in ledger["holes"]),
                      "version": ledger["version_pointer"]["target_ASCII"],
                      "positive_parser_cases": ledger["parser_tests"]["positive_cases"],
                      "rejected_parser_cases": ledger["parser_tests"]["negative_cases"],
                      "sealed": (HERE / "final-audit.json").exists()}, indent=2))


if __name__ == "__main__":
    main()
