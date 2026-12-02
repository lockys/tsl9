"""R81 finite host-only carrier metadata/integrity checker.

Does not run the retained extractor, decompress ZIP members, call a service,
execute firmware, read APK member bodies, or emit decoded firmware/identity.
Only --write modifies this checker's own directory. Default mode is read-only.
"""
from pathlib import Path
import hashlib
import json
import re
import struct
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = {}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(rel):
    raw = (ROOT / rel).read_bytes()
    INPUTS[rel] = {"path": rel, "bytes": len(raw), "sha256": digest(raw)}
    return raw


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "duplicate-json-key")
        obj[key] = value
    return obj


def parse(rel):
    return json.loads(read(rel), object_pairs_hook=unique_object)


def carrier(kind):
    folder = "apk-analysis/tsl9-server-current/"
    names = sorted(p.name for p in (ROOT / folder).iterdir()
                   if re.fullmatch(kind + r"-response-[0-9]{4}\.json", p.name))
    require(bool(names), "no-response-files")
    ordinal = 0
    rows = []
    sources = []
    metadata = None
    keys = {"success", "hex", "CheckCode", "PageCount", "BytesCount", "PackSize"}
    for name in names:
        rel = folder + name
        response = parse(rel)
        require(set(response) == keys, "unexpected-response-fields")
        start = int(re.search(r"([0-9]{4})\.json$", name)[1])
        require(start == ordinal and response["success"] is True, "response-start-status")
        current = {key: response[key] for key in ("PageCount", "BytesCount", "PackSize")}
        require(all(type(value) is int and value > 0 for value in current.values()), "metadata-types")
        require(metadata is None or metadata == current, "metadata-inconsistent")
        metadata = current
        require(metadata["PackSize"] == 1026, "page-size")
        hexes, codes = response["hex"], response["CheckCode"]
        require(isinstance(hexes, list) and isinstance(codes, list)
                and len(hexes) == len(codes) and len(hexes) > 0, "array-shape")
        lengths = set()
        for value, code in zip(hexes, codes):
            require(isinstance(value, str) and re.fullmatch(r"(?:[0-9a-fA-F]{2})+", value), "hex-shape")
            row = bytes.fromhex(value)
            require(len(row) == 1026 and int.from_bytes(row[:2], "big") == ordinal, "row-size-sequence")
            require(type(code) is int and code == sum(row) % 65536, "row-checkcode")
            lengths.add(len(value))
            rows.append(row)
            ordinal += 1
        sources.append({**INPUTS[rel], "start_page": start, "pages": len(hexes),
                        "hex_char_lengths": sorted(lengths), "json_fields": sorted(keys),
                        "strict_json_parse": True, "duplicate_keys": False})
    transport = b"".join(rows)
    payload = b"".join(row[2:] for row in rows)
    require(ordinal == metadata["PageCount"]
            and len(transport) == metadata["BytesCount"]
            and len(transport) == ordinal * 1026, "total-completeness")
    round_trip = b"".join(i.to_bytes(2, "big") + payload[i*1024:(i+1)*1024]
                          for i in range(ordinal))
    require(round_trip == transport, "roundtrip")
    files = []
    for shape, derived in (("transport", transport), ("payload", payload)):
        rel = folder + f"TSL9-{kind}-api-{shape}.bin"
        require(read(rel) == derived, "derived-carrier-mismatch")
        files.append({**INPUTS[rel], "shape": shape, "response_derived_exact_match": True})
    return {"kind": kind, "responses": sources, "response_metadata": metadata,
            "pages": ordinal, "first_page": 0, "last_page": ordinal - 1,
            "all_page_sizes_ordinals_checkcodes_valid": True,
            "only_removed_bytes": ordinal * 2, "removed_field": "two-byte big-endian page ordinal",
            "payload_bytes": len(payload), "transport_bytes": len(transport),
            "round_trip": True, "carriers": files,
            "payload_file_interval": [0, len(payload)], "version_field_in_responses": False}


def zip_metadata(rel, compare_folder=None):
    """Hash archive, inspect headers/ranges; never open/decompress a member."""
    p = ROOT / rel
    raw_hash = digest(read(rel))
    entries = []
    gaps = []
    cursor = 0
    with zipfile.ZipFile(p) as z, p.open("rb") as f:
        for item in sorted(z.infolist(), key=lambda x: x.header_offset):
            if item.header_offset != cursor:
                gaps.append([cursor, item.header_offset])
            f.seek(item.header_offset)
            header = f.read(30)
            sig, ver, flags, method, tm, dt, crc, csz, usz, nlen, xlen = struct.unpack("<I5H3I2H", header)
            require(sig == 0x04034B50 and not flags & 1, "zip-header-encryption")
            name = f.read(nlen).decode("utf-8" if flags & 0x800 else "cp437")
            require(name == item.filename and method == item.compress_type, "zip-local-central-name")
            start = item.header_offset + 30 + nlen + xlen
            end = start + item.compress_size
            descriptor_bytes = 0
            if flags & 8:
                f.seek(end)
                first = struct.unpack("<I", f.read(4))[0]
                descriptor_bytes = 16 if first == 0x08074B50 else 12
                f.seek(end + (4 if descriptor_bytes == 16 else 0))
                dc, ds, du = struct.unpack("<III", f.read(12))
                require((dc, ds, du) == (item.CRC, item.compress_size, item.file_size), "zip-descriptor")
            else:
                require((crc, csz, usz) == (item.CRC, item.compress_size, item.file_size), "zip-sizes-crc")
            cursor = end + descriptor_bytes
            entry = {"name": item.filename, "bytes": item.file_size,
                     "compressed_bytes": item.compress_size, "crc32": f"{item.CRC:08x}",
                     "local_record_interval": [item.header_offset, cursor],
                     "compressed_body_interval_not_decoded": [start, end], "descriptor_bytes": descriptor_bytes}
            if compare_folder:
                target = compare_folder + item.filename
                require((ROOT / target).is_file(), "zip-local-copy-missing")
                local = read(target)
                require(len(local) == item.file_size and zlib.crc32(local) == item.CRC, "zip-local-size-crc")
                entry["local_source"] = INPUTS[target]
                entry["local_size_crc_match"] = True
            entries.append(entry)
        if cursor != z.start_dir:
            gaps.append([cursor, z.start_dir])
        f.seek(-min(p.stat().st_size, 65557), 2)
        tail = f.read()
        index = tail.rfind(b"PK\x05\x06")
        require(index >= 0, "zip-eocd-missing")
        eocd = p.stat().st_size - len(tail) + index
        sig, disk, diskcd, count1, count2, cdsz, cdoff, comment = struct.unpack_from("<I4H2IH", tail, index)
        require(disk == diskcd == 0 and count1 == count2 == len(entries), "zip-directory-count")
        require(cdoff == z.start_dir and cdoff + cdsz == eocd, "zip-central-extent")
        trailing = p.stat().st_size - eocd - 22 - comment
        require(not gaps and trailing == 0 and comment == 0, "zip-extra-carrier-range")
    return {"path": rel, "bytes": p.stat().st_size, "sha256": raw_hash, "members": entries,
            "member_count": len(entries), "local_prefix_or_gaps": gaps, "trailing_bytes": trailing,
            "comment_bytes": comment, "central_interval": [cdoff, eocd],
            "eocd_interval": [eocd, p.stat().st_size], "all_local_headers_consistent": True,
            "decompressed_members": 0, "new_body_selected": False}


def apk_metadata():
    rel = "apk-analysis/TSL-electronic-module-1.2.7.apk"
    with zipfile.ZipFile(ROOT / rel) as z:
        rows = [{"name": i.filename, "bytes": i.file_size, "crc32": f"{i.CRC:08x}"} for i in z.infolist()]
    broad = re.compile(r"firmware|\.bin(?:$|/)|\.hex(?:$|/)|boot|ota", re.I)
    strict = re.compile(r"firmware|(^|[/_.-])(?:boot|ota)(?:[/_.-]|$)|\.(?:bin|hex)$", re.I)
    nested = re.compile(r"\.(?:wxapkg|zip|jar|apk|xapk|7z|rar)$", re.I)
    return {"path": rel, "bytes": (ROOT / rel).stat().st_size,
            "mode": "ZIP member name/uncompressed-size/CRC inventory only", "member_bodies_read": 0,
            "member_count": len(rows), "members": rows,
            "broad_name_matches": [i for i in rows if broad.search(i["name"])],
            "strict_name_matches": [i for i in rows if strict.search(i["name"])],
            "nested_container_name_matches": [i for i in rows if nested.search(i["name"])],
            "cannot_exclude_obfuscated_or_nested_firmware": True}


def other_sources():
    t6 = []
    for kind in ("boot", "runtime"):
        folder = "apk-analysis/tsl6-public-archive/original/"
        m = parse(folder + kind + ".manifest.json")
        data = read(folder + kind + ".bin")
        require(len(data) == m["byte_count"] and digest(data) == m["sha256"], "tsl6-manifest-hash")
        require(len(data) == m["page_count"] * m["page_size"] and m["page_size"] == 1026, "tsl6-shape")
        t6.append({"declared_model": "TSL6", "kind": kind, "transport": INPUTS[folder+kind+".bin"],
                   "page_count": m["page_count"], "page_size": m["page_size"],
                   "payload_size_by_framing_arithmetic_only": m["page_count"] * 1024,
                   "manifest_matches": True, "substitute_for_tsl9": False,
                   "identity_values_withheld": True, "no_payload_borrowed": True})
    a = parse("apk-analysis/tsl6-public-archive/original/archive.manifest.json")
    require(len(a["artifacts"]) == 2, "tsl6-artifact-count")
    for entry, summary in zip(a["artifacts"], t6):
        require(entry["kind"] == summary["kind"] and entry["sha256"] == summary["transport"]["sha256"], "tsl6-archive-chain")
    artifact = parse("apk-analysis/vendor-updater/artifact.json")
    pe = parse("apk-analysis/vendor-updater/pe-format.json")
    resources = parse("apk-analysis/vendor-updater/rea-pe-resource-evidence.json")["normalized_result"]
    selected = parse("apk-analysis/vendor-updater/selected-strings.json")
    string_classes = []
    for label, pattern in (("firmware-retrieval-name", r"GetFirmware"),
                           ("TSL9-model-name", r"TSL9"), ("firmware-filename-suffix", r"\.(?:bin|hex|zip)(?:$|[\s\"'])")):
        string_classes.append({"class": label, "matching_offsets": [x["offset"] for x in selected if re.search(pattern, x["value"], re.I)]})
    return {"tsl6": t6, "tsl6_provenance": {"original_archive_metadata_present": True,
            "declared_source_and_method_fields_present": isinstance(a.get("source"), str) and isinstance(a.get("method"), str),
            "identity_values_withheld": True, "not_an_independent_tsl9_image": True},
            "vendor_updater": {"mode": "retained metadata only; no executable read/run",
            "reported_executable_bytes": artifact["bytes"], "reported_executable_sha256": artifact["sha256"].lower(),
            "reported_executed": artifact["executed"],
            "reported_pe": {k: pe[k] for k in ("machine", "optionalMagic", "clrRva", "clrSize", "sections")},
            "resource_metadata_coverage": resources["coverage"],
            "resource_descriptors": [{"index": x["index"], "type_id": x["type"].get("id"),
                                      "payload_rva": x["payload"].get("rva"), "payload_sha256": x["payload"].get("sha256")}
                                     for x in resources["resources"]],
            "selected_string_classes_only": string_classes,
            "no_retained_same_image_tsl9_tail_provider_identified": True,
            "does_not_rule_out_unexamined_executable_content": True}}


def derive():
    # R81 is appendable. Pin only the initial question/safety prefix, not its
    # later stack-binding admissions, and do not claim whole-file immutability.
    scope_rel = "apk-analysis/tsl9-function-hardware/eighty-first-round/SCOPE.md"
    scope_lines = (ROOT / scope_rel).read_bytes().splitlines(keepends=True)
    scope_prefix = b"".join(scope_lines[:47])
    require(b"do not repeat it casually or substitute a public-board guess." in scope_prefix,
            "scope-prefix-boundary")
    INPUTS[scope_rel] = {"path": scope_rel, "mode": "prefix_only", "lines": [1, 47],
                         "bytes": len(scope_prefix), "sha256": digest(scope_prefix)}
    images = [carrier("boot"), carrier("runtime")]
    verification = parse("apk-analysis/tsl9-server-current/verification.json")
    for got, old in zip(images, verification["images"]):
        require(got["kind"] == old["kind"] and got["payload_bytes"] == old["payloadBytes"]
                and got["transport_bytes"] == old["transportBytes"], "verification-shape")
        by_shape = {x["shape"]: x for x in got["carriers"]}
        require(by_shape["payload"]["sha256"] == old["payloadSHA256"]
                and by_shape["transport"]["sha256"] == old["transportSHA256"], "verification-sha")
    package = parse("apk-analysis/tsl9-server-current/package-verification.json")
    z9 = zip_metadata("apk-analysis/TSL9-api-firmware.zip", "apk-analysis/tsl9-server-current/")
    require(z9["sha256"] == package["sha256"] and z9["bytes"] == package["bytes"], "package-sha")
    z6 = zip_metadata("apk-analysis/TSL6-firmware-archive.zip")
    others = other_sources()
    apk = apk_metadata()
    # Metadata/static source only: never execute the extractor or startup/code.
    extra_paths = ["apk-analysis/tsl9-server-current/verification-console.json",
                   "apk-analysis/tsl9-server-current/boot-riscv-startup.txt",
                   "apk-analysis/tsl9-server-current/runtime-riscv-startup.txt",
                   "apk-analysis/tsl9-reconstruction-analysis/findings.md"]
    for rel in extra_paths:
        read(rel)
    source = read("apk-analysis/tsl9-server-current/verify-and-extract.mjs").decode("utf-8")
    lines = source.splitlines()
    require("row.subarray(2)" in lines[60] and "reconstructed.equals(transport)" in lines[67], "extractor-audit-anchor")
    base_source = (ROOT / "apk-analysis/tsl9-reconstruction-analysis/findings.md").read_text(encoding="utf-8")
    require("0x1848C" in base_source and "0x1048C" in base_source and 0x1848C - 0x1048C == 0x8000, "base-provenance-anchor")
    runtime = images[1]
    require(runtime["payload_bytes"] == 0x12C00 and 0x8000 + runtime["payload_bytes"] == 0x1AC00, "runtime-model-end")
    evidence = {"schema": "r81-carrier-coverage-v1", "passed": True,
                "images": images, "tsl9_zip": z9, "tsl6_zip": z6, "other_sources": others,
                "extractor_static_audit": {"source": INPUTS["apk-analysis/tsl9-server-current/verify-and-extract.mjs"],
                    "never_executed": True, "checks": [
                    {"lines": [15, 28], "meaning": "sorted response starts must equal contiguous expectedPage"},
                    {"lines": [30, 50], "meaning": "complete strict hex rows, fixed lengths, BE16 ordinal and additive checksum"},
                    {"lines": [58, 60], "meaning": "exact PageCount and BytesCount completion; no partial trailing page"},
                    {"lines": [61, 68], "meaning": "remove only two-byte ordinal and prove byte-exact reconstruction"},
                    {"lines": [74, 78], "meaning": "string .slice(0,180) limits report text, not firmware output"},
                    {"lines": [111, 116], "meaning": "report labels integrity-only, version inference, incomplete physical-flash evidence"}],
                    "no_tail_trim_found_in_payload_path": True},
                "coverage_model": {"base": "0x8000", "base_is_analysis_model_not_physical_attestation": True,
                    "source": "apk-analysis/tsl9-reconstruction-analysis/findings.md", "lines": [24, 32],
                    "independent_metadata_vector_minus_stub": {"vector": "0x1848C", "file_offset": "0x1048C", "difference": "0x8000"},
                    "payload_file_interval": ["0x0", "0x12C00"], "mapped_interval": ["0x8000", "0x1AC00"],
                    "missing_mapped_interval": ["0x1AC00", "0x1AD10"],
                    "missing_payload_file_interval": ["0x12C00", "0x12D10"], "missing_bytes": 272,
                    "in_retained_response_transport_payload": False, "physical_read_extent_established": False},
                "boot_coverage_model": {"base": "0x1000", "payload_bytes": images[0]["payload_bytes"],
                    "mapped_interval": ["0x1000", "0x4000"],
                    "not_the_entire_reserved_slot_to_0x8000": True,
                    "not_a_same_runtime_tail_provider": True},
                "bounded_conclusion": "No justified same-image provider for the 272-byte model tail in the examined retained carriers. APK body absence and updater code/data absence were not established.",
                "version_provenance": {"responses_have_no_version_field": True,
                    "offered_version_association_is_inference": True, "same_prefix_not_used_as_identity_proof": True},
                "source_groups": [{"name": "TSL9 retained response capture", "independent_group_count": 1,
                    "derived_copies": "four carriers, verification, and 16-member ZIP are representations of the same capture"},
                    {"name": "TSL6 retained public archive", "independent_group_count": 1, "different_model_not_substitutable": True},
                    {"name": "APK inventory and updater metadata", "same_image_provider_not_established": True}],
                "required_new_condition": "A separately justified same-runtime-image source covering file offsets 0x12C00..0x12D10 (or a proven corrected mapping/domain); this checker authorizes no acquisition or body selection.",
                "excluded": ["round/model-root/prior/export/build duplicates as independent sources", "new original payload selection", "other-model byte borrowing", "erased padding", "network/extractor execution", "native/target execution"]}
    return evidence, apk, {"schema": "r81-original-source-inputs-v1", "files": sorted(INPUTS.values(), key=lambda x: x["path"]),
                           "apk_body_not_hashed_or_read": True,
                           "apk_inventory_sha256": digest((json.dumps(apk, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode())}


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def main():
    writing = sys.argv[1:] == ["--write"]
    require(writing or not sys.argv[1:], "arguments")
    require(not writing or not (HERE / "final-audit.json").exists(), "sealed-evidence-is-read-only")
    evidence, apk, inputs = derive()
    reports = {"carrier-evidence.json": evidence, "apk-member-inventory.json": apk, "source-inputs.json": inputs}
    for name, obj in reports.items():
        raw = encoded(obj)
        if writing:
            (HERE / name).write_bytes(raw)
        else:
            require((HERE / name).read_bytes() == raw, "report-readback-mismatch-" + name)
    if (HERE / "final-audit.json").exists():
        audit = json.loads((HERE / "final-audit.json").read_bytes())
        require(audit["passed"] is True and audit["sealed"] is True and audit["target_ready"] is False, "seal-status")
        expected = {x["path"] for x in audit["members"]} | {"final-audit.json"}
        require({p.name for p in HERE.iterdir() if p.is_file()} == expected, "seal-member-set")
        for item in audit["members"]:
            raw = (HERE / item["path"]).read_bytes()
            require(len(raw) == item["bytes"] and digest(raw) == item["sha256"], "seal-member-hash")
    print(json.dumps({"passed": True, "mode": "write-owned-evidence" if writing else "read-only-verify",
                      "source_inputs": len(INPUTS), "responses": 5, "runtime_payload_bytes": 76800,
                      "missing_model_tail_bytes": 272, "new_body_selected": False,
                      "target_ready": False, "sealed": (HERE / "final-audit.json").exists()}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Only stable error class/code; never dump parsed records or payload.
        print(json.dumps({"passed": False, "error_class": type(error).__name__,
                          "error_code": str(error) if isinstance(error, ValueError) else "metadata-check-failed"}))
        sys.exit(1)
