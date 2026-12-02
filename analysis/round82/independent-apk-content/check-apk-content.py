"""Finite R82 local content checker. Never executes or extracts an APK body.

Outputs only hashes, names, sizes, ranges and comparison metadata in this
directory. No network, target runtime, emulator, compiler or third-party deps.
"""
from pathlib import Path
from collections import Counter
import argparse
import base64
import hashlib
import io
import json
import math
import re
import struct
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
APK = "apk-analysis/TSL-electronic-module-1.2.7.apk"
APK_SHA = "10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee"
MAX_BODY = 64 * 1024 * 1024
MAX_DECODED = 256 * 1024 * 1024
MAX_MEMBERS = 10000
MAX_DEPTH = 3
MAX_ENCODED_CANDIDATES = 100000
EXPECTED_ROOT_COUNT = 1805
EXPECTED_ROOT_BYTES = 132385964
EXPECTED_REFERENCES = {
    "boot-payload": (12288, "650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb"),
    "boot-transport": (12312, "1c92aeec56a2322a6d082b02aeed345e9e777a1d961098abc80f6287be23ceda"),
    "runtime-payload": (76800, "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"),
    "runtime-transport": (76950, "16c86c71f4ac93136adf6e79730486d9c528d1f10578327a249767e86d5cb6f7"),
}


def require(ok, code):
    if not ok:
        raise ValueError(code)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def quality(data):
    counts = Counter(data)
    return {"distinct_bytes": len(counts), "entropy_bits_per_byte": round(-sum((n/len(data))*math.log2(n/len(data)) for n in counts.values()), 6),
            "uniform": len(counts) == 1}


def positions(data, pattern):
    """All overlapping matches, compact consecutive offset runs, no cap loss."""
    runs = []
    if len(set(pattern)) == 1:
        for match in re.finditer(re.escape(pattern[:1]) + b"{" + str(len(pattern)).encode() + b",}", data):
            runs.append([match.start(), match.end() - len(pattern)])
    else:
        at = data.find(pattern)
        while at >= 0:
            if runs and runs[-1][1] + 1 == at:
                runs[-1][1] = at
            else:
                runs.append([at, at])
            at = data.find(pattern, at + 1)
    return runs


def classify(data, name):
    low = name.lower()
    if data.startswith(b"\x7fELF"): return "ELF-native (not semantically decoded)"
    if data.startswith(b"dex\n"): return "DEX (not semantically decoded)"
    if data.startswith(b"\0asm"): return "WebAssembly (not semantically decoded/executed)"
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return "PNG (image stream not decoded)"
    if data.startswith(b"\xff\xd8\xff"): return "JPEG (image stream not decoded)"
    if data.startswith((b"GIF87a", b"GIF89a")): return "GIF (image stream not decoded)"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP": return "WebP (image stream not decoded)"
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE": return "WAV (audio stream not decoded)"
    if data.startswith((b"wOFF", b"wOF2", b"OTTO", b"\x00\x01\x00\x00")): return "font/resource (not semantically decoded)"
    if data.startswith(b"\x1f\x8b"): return "gzip container candidate"
    if data.startswith(b"\x03\x00\x08\x00"): return "Android binary XML (not semantically decoded)"
    if data.startswith(b"\x02\x00\x0c\x00"): return "Android resource table (not semantically decoded)"
    if data.startswith(b"V1MMWX"): return "encrypted wxapkg candidate (not decrypted)"
    if len(data) >= 14 and data[0] == 0xBE and data[13] == 0xED: return "wxapkg candidate"
    if data.startswith((b"PK\x03\x04", b"PK\x05\x06")): return "ZIP candidate"
    if not data: return "empty"
    if low.endswith((".js", ".json", ".html", ".htm", ".css", ".txt", ".xml", ".svg", ".properties", ".mf", ".version")):
        try:
            data.decode("utf-8")
            return "UTF-8 text (inert bytes; not executed)"
        except UnicodeDecodeError:
            return "named text with non-UTF8/custom content"
    return "other binary/custom/opaque content"


class Audit:
    def __init__(self):
        self.nodes = []
        self.containers = []
        self.matches = []
        self.comparisons = []
        self.candidates = []
        self.skipped = []
        self.invalid = []
        self.inputs = []
        self.refs = {}
        self.patterns = []
        self.pattern_bytes = []
        self.used_decoded = 0
        self.root_remaining = EXPECTED_ROOT_BYTES
        self.member_count = 0
        self.root_read_count = 0
        self.root_read_bytes = 0
        self.encoded_bytes = 0
        self.encoded_seen = 0
        self.max_depth_seen = 0
        self.type_counts = Counter()
        self.type_bytes = Counter()
        self.load_references()

    def add_pattern(self, data, role):
        for i, previous in enumerate(self.pattern_bytes):
            if data == previous:
                self.patterns[i]["roles"].append(role)
                return
        self.pattern_bytes.append(data)
        self.patterns.append({"id": f"p{len(self.patterns):02d}", "bytes": len(data), "sha256": sha(data),
                              "quality": quality(data), "roles": [role]})

    def load_references(self):
        for key, (size, expected) in EXPECTED_REFERENCES.items():
            kind, form = key.split("-")
            rel = f"apk-analysis/tsl9-server-current/TSL9-{kind}-api-{form}.bin"
            data = (ROOT / rel).read_bytes()
            require(len(data) == size and sha(data) == expected, "reference-integrity")
            self.refs[key] = data
            self.inputs.append({"path": rel, "bytes": size, "sha256": expected, "same_capture_group": "retained-tsl9-api"})
            self.add_pattern(data, {"reference": key, "kind": "full", "reference_offset": 0})
            self.add_pattern(data[:64], {"reference": key, "kind": "head64", "reference_offset": 0})
            self.add_pattern(data[-64:], {"reference": key, "kind": "tail64", "reference_offset": size-64})
            for label, offsets in (("informative-head64", range(size-63)),
                                   ("informative-tail64", range(size-64, -1, -1))):
                offset = next((o for o in offsets if len(set(data[o:o+64])) >= 16), None)
                require(offset is not None, "no-informative-reference-window")
                self.add_pattern(data[offset:offset+64], {"reference": key, "kind": label, "reference_offset": offset})

    def take_budget(self, size, depth, location, root_member=False, encoded=False):
        if root_member:
            self.root_remaining -= size
        reason = None
        if size > MAX_BODY: reason = "single-body-64MiB"
        elif depth > MAX_DEPTH: reason = "depth-3"
        elif self.used_decoded + size + self.root_remaining > MAX_DECODED: reason = "aggregate-256MiB-with-root-reservation"
        elif not encoded and self.member_count >= MAX_MEMBERS: reason = "member-count-10000"
        if reason:
            self.skipped.append({"location": location, "bytes": size, "reason": reason})
            return False
        self.used_decoded += size
        if encoded: self.encoded_bytes += size
        else: self.member_count += 1
        return True

    def scan(self, data, node_id):
        compared = set()
        for descriptor, pattern in zip(self.patterns, self.pattern_bytes):
            runs = positions(data, pattern)
            if not runs: continue
            count = sum(b-a+1 for a, b in runs)
            self.matches.append({"node": node_id, "pattern": descriptor["id"], "count": count,
                                 "offset_runs_inclusive_step1": runs,
                                 "padding_only_low_information": descriptor["quality"]["uniform"]})
            # Uniform padding is not a same-image candidate. For informative
            # or head matches compare the entire available reference overlap.
            if descriptor["quality"]["uniform"]: continue
            for first, last in runs:
                for at in range(first, last+1):
                    for role in descriptor["roles"]:
                        reference = role["reference"]
                        base = at - role["reference_offset"]
                        pair = (reference, base)
                        if pair in compared: continue
                        compared.add(pair)
                        ref = self.refs[reference]
                        rs, ns = max(0, -base), max(0, base)
                        size = min(len(ref)-rs, len(data)-ns)
                        actual, expected = data[ns:ns+size], ref[rs:rs+size]
                        equal = actual == expected
                        mismatch = None if equal else next(i for i, (a,b) in enumerate(zip(actual, expected)) if a != b)
                        covered = base >= 0 and base + len(ref) <= len(data)
                        row = {"node": node_id, "reference": reference, "trigger_pattern": descriptor["id"],
                               "candidate_reference_start_in_node": base,
                               "compared_node_interval": [ns, ns+size], "compared_reference_interval": [rs, rs+size],
                               "compared_bytes": size, "entire_overlap_equal": equal,
                               "first_mismatch_relative_to_overlap": mismatch,
                               "whole_reference_covered": covered, "whole_reference_exact": covered and equal,
                               "same_version_or_physical_mapping_established": False}
                        extra = max(0, len(data)-(base+len(ref)))
                        row["bytes_following_reference_end"] = extra
                        if reference == "runtime-payload" and equal and covered and extra >= 272:
                            row["candidate_following_272_sha256"] = sha(data[base+len(ref):base+len(ref)+272])
                            row["new_provider_requires_separate_admission"] = True
                        self.comparisons.append(row)

    def encoded_views(self, data, node_id, depth):
        # Deliberately finite: contiguous ASCII hex and standard base64 tokens.
        # No recursive text-decoder search or arbitrary unpacking.
        for encoding, regex in (("contiguous-ascii-hex", rb"[0-9a-fA-F]{128,}"),
                                ("standard-base64-token", rb"[A-Za-z0-9+/]{86,}={0,2}")):
            for match in re.finditer(regex, data):
                token = match.group()
                phases = (0, 1) if encoding == "contiguous-ascii-hex" and len(token) >= 129 else (0,)
                for phase in phases:
                    self.encoded_seen += 1
                    if self.encoded_seen > MAX_ENCODED_CANDIDATES:
                        self.skipped.append({"node": node_id, "reason": "encoded-candidate-count-100000", "remaining_candidates_not_enumerated": True})
                        return
                    source = {"parent_node": node_id, "encoding": encoding,
                              "source_byte_interval": [match.start()+phase, match.end()], "hex_nibble_phase": phase}
                    value = token[phase:]
                    try:
                        if encoding == "contiguous-ascii-hex":
                            value = value[:len(value)//2*2]
                            source["source_byte_interval"][1] = match.start()+phase+len(value)
                            decoded = bytes.fromhex(value.decode("ascii"))
                        else:
                            if len(value.rstrip(b"=")) % 4 == 1: raise ValueError("length")
                            decoded = base64.b64decode(value + b"="*((-len(value))%4), validate=True)
                            canonical = base64.b64encode(decoded)
                            if value != canonical and not (b"=" not in value and value == canonical.rstrip(b"=")):
                                raise ValueError("canonical")
                    except (ValueError, base64.binascii.Error):
                        self.invalid.append({**source, "reason": "not-canonical-supported-encoding"})
                        continue
                    if not self.take_budget(len(decoded), depth+1, source, encoded=True): continue
                    candidate_id = f"e{len(self.candidates):05d}"
                    row = {"id": candidate_id, **source, "decoded_bytes": len(decoded), "decoded_sha256": sha(decoded),
                           "depth": depth+1, "raw_decoded_offset_origin": 0,
                           "offset_mapping": "source_start+2*decoded_offset" if encoding == "contiguous-ascii-hex" else "source_start+4*floor(decoded_offset/3); base64 groups cover 3 decoded bytes"}
                    self.candidates.append(row)
                    self.scan(decoded, candidate_id)
                    self.parse_container(decoded, candidate_id, depth+1, "encoded-view")

    def visit(self, data, name, parent, depth, origin, expected_crc=None):
        node_id = f"n{len(self.nodes):05d}"
        crc = zlib.crc32(data)
        require(expected_crc is None or crc == expected_crc, "member-crc")
        kind = classify(data, name)
        self.max_depth_seen = max(self.max_depth_seen, depth)
        self.type_counts[kind] += 1
        self.type_bytes[kind] += len(data)
        self.nodes.append({"id": node_id, "parent": parent, "name": name, "depth": depth,
                           "bytes": len(data), "sha256": sha(data), "crc32": f"{crc:08x}",
                           "crc_role": ("stored gzip CRC verified" if origin.get("container_kind") == "gzip"
                                        else "stored ZIP CRC verified") if expected_crc is not None else "computed only; no wxapkg CRC field",
                           "body_type": kind, "source": origin,
                           "all_body_bytes_read": True, "raw_patterns_scanned": True})
        self.scan(data, node_id)
        self.encoded_views(data, node_id, depth)
        self.parse_container(data, node_id, depth, name)
        return node_id

    def parse_container(self, data, parent, depth, name):
        if data.startswith(b"\x1f\x8b"):
            try:
                self.gzip(data, parent, depth)
            except (ValueError, struct.error, zlib.error):
                self.skipped.append({"node": parent, "reason": "gzip-header-deflate-CRC-ISIZE-or-trailing-data-validation-failed"})
            return
        wx_magic = len(data) >= 14 and data[0] == 0xBE and data[13] == 0xED
        if wx_magic or name.lower().endswith(".wxapkg"):
            try:
                self.wx(data, parent, depth)
            except (ValueError, struct.error, UnicodeDecodeError):
                self.skipped.append({"node": parent, "reason": "wxapkg-header-index-range-validation-failed"})
            return
        zip_candidate = data.startswith((b"PK\x03\x04", b"PK\x05\x06")) or b"PK\x05\x06" in data[-65557:]
        if zip_candidate:
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    self.zip(data, z, parent, depth, False)
            except (ValueError, zipfile.BadZipFile, struct.error, UnicodeDecodeError):
                self.skipped.append({"node": parent, "reason": "ZIP-signature-candidate-invalid-or-unsupported"})

    def gzip(self, data, parent, depth):
        """Validate/decode every concatenated RFC1952 member within budgets.

        Header name/comment bytes are skipped without preserving their values.
        Output allocation is bounded before decompression, not just afterward.
        """
        record = {"kind": "gzip", "node": parent, "members": [], "children_read": 0,
                  "complete": False, "concatenated_members_explicitly_supported": True,
                  "name_and_comment_values_retained": False}
        self.containers.append(record)
        cursor = 0
        while cursor < len(data):
            require(len(record["members"]) < MAX_MEMBERS and cursor+10 <= len(data), "gzip-member-count-header")
            require(data[cursor:cursor+3] == b"\x1f\x8b\x08", "gzip-magic-method")
            flags = data[cursor+3]
            require(not flags & 0xE0, "gzip-reserved-flags")
            pos = cursor+10
            extra_length = name_length = comment_length = 0
            if flags & 4:
                require(pos+2 <= len(data), "gzip-extra-size")
                extra_length = struct.unpack_from("<H", data, pos)[0]
                pos += 2+extra_length
                require(pos <= len(data), "gzip-extra-bounds")
            for bit, label in ((8,"name"),(16,"comment")):
                if flags & bit:
                    end = data.find(b"\0", pos)
                    require(end >= 0, "gzip-optional-header-terminator")
                    if label == "name": name_length = end-pos
                    else: comment_length = end-pos
                    pos = end+1
            if flags & 2:
                require(pos+2 <= len(data), "gzip-fhcrc-range")
                require(struct.unpack_from("<H",data,pos)[0] == zlib.crc32(data[cursor:pos]) & 0xFFFF,
                        "gzip-fhcrc")
                pos += 2
            location = {"container": parent, "container_kind": "gzip", "member_index": len(record["members"])}
            if depth+1 > MAX_DEPTH or self.member_count >= MAX_MEMBERS:
                self.skipped.append({**location, "reason": "gzip-depth-or-member-budget", "remaining_members_not_decoded": True})
                return
            allowed = min(MAX_BODY, MAX_DECODED-self.used_decoded-self.root_remaining)
            if allowed < 0:
                self.skipped.append({**location, "reason": "gzip-decoded-byte-budget", "remaining_members_not_decoded": True})
                return
            decoder = zlib.decompressobj(-zlib.MAX_WBITS)
            output = decoder.decompress(data[pos:], allowed+1)
            if len(output) > allowed:
                self.skipped.append({**location, "reason": "gzip-output-budget-stop", "allowed_decoded_bytes": allowed,
                                     "remaining_members_not_decoded": True})
                return
            require(decoder.eof and not decoder.unconsumed_tail, "gzip-deflate-incomplete")
            compressed_end = len(data)-len(decoder.unused_data)
            require(compressed_end+8 <= len(data), "gzip-trailer-range")
            crc, isize = struct.unpack_from("<II",data,compressed_end)
            require(crc == zlib.crc32(output) and isize == len(output) % (1<<32), "gzip-CRC-ISIZE")
            origin = {**location, "header_interval_in_parent": [cursor,pos],
                      "compressed_interval_in_parent": [pos,compressed_end],
                      "trailer_interval_in_parent": [compressed_end,compressed_end+8],
                      "decoded_offset_origin": 0, "decoded_to_physical_byte_mapping": "compressed interval; no direct byte mapping"}
            member = {"index": len(record["members"]), "header_interval": [cursor,pos],
                      "header_flags": flags, "header_extra_bytes": extra_length,
                      "header_name_bytes": name_length, "header_comment_bytes": comment_length,
                      "header_crc_present": bool(flags&2), "deflate_interval": [pos,compressed_end],
                      "trailer_interval": [compressed_end,compressed_end+8],
                      "stored_crc32": f"{crc:08x}", "stored_isize": isize,
                      "decoded_bytes": len(output), "decoded_sha256": sha(output),
                      "crc32_and_isize_verified": True}
            record["members"].append(member)
            require(self.take_budget(len(output), depth+1, origin), "gzip-reserved-budget-invariant")
            child = self.visit(output, f"<gzip-member-{member['index']:04d}>", parent, depth+1, origin, crc)
            member["decoded_node"] = child
            record["children_read"] += 1
            cursor = compressed_end+8
        record["complete"] = True
        record["member_count"] = len(record["members"])
        record["all_input_bytes_accounted"] = cursor == len(data)

    def wx(self, data, parent, depth):
        require(len(data) >= 18, "wx-header-size")
        first, reserved, index_bytes, body_bytes, last = struct.unpack_from(">BIIIB", data)
        require(first == 0xBE and last == 0xED and 14+index_bytes+body_bytes == len(data), "wx-header")
        body_start = 14 + index_bytes
        count = struct.unpack_from(">I", data, 14)[0]
        require(count <= MAX_MEMBERS and index_bytes >= 4, "wx-index-count")
        cursor = 18
        entries = []
        for i in range(count):
            require(cursor+4 <= body_start, "wx-name-length-range")
            nlen = struct.unpack_from(">I", data, cursor)[0]
            cursor += 4
            require(0 < nlen <= 65536 and cursor+nlen+8 <= body_start, "wx-name-range")
            name = data[cursor:cursor+nlen].decode("utf-8")
            require("\0" not in name, "wx-name-null")
            cursor += nlen
            offset, size = struct.unpack_from(">II", data, cursor)
            cursor += 8
            require(body_start <= offset <= len(data) and offset+size <= len(data), "wx-body-range")
            entries.append({"index": i, "name": name, "offset": offset, "bytes": size})
        require(cursor == body_start, "wx-index-exact-end")
        cursor = body_start
        gaps, overlaps = [], []
        for entry in sorted(entries, key=lambda e: (e["offset"], e["index"])):
            if entry["offset"] > cursor: gaps.append([cursor, entry["offset"]])
            if entry["offset"] < cursor: overlaps.append([entry["offset"], min(cursor, entry["offset"]+entry["bytes"])])
            cursor = max(cursor, entry["offset"]+entry["bytes"])
        if cursor < len(data): gaps.append([cursor, len(data)])
        pair_overlaps = []
        for i, a in enumerate(entries):
            for b in entries[i+1:]:
                lo = max(a["offset"], b["offset"])
                hi = min(a["offset"]+a["bytes"], b["offset"]+b["bytes"])
                if lo >= hi: continue
                a_contains_b = a["offset"] <= b["offset"] and a["offset"]+a["bytes"] >= b["offset"]+b["bytes"]
                b_contains_a = b["offset"] <= a["offset"] and b["offset"]+b["bytes"] >= a["offset"]+a["bytes"]
                pair_overlaps.append({"indices": [a["index"],b["index"]], "names": [a["name"],b["name"]],
                    "shared_physical_interval": [lo,hi], "shared_bytes": hi-lo,
                    "relationship": "contained-index-view" if a_contains_b or b_contains_a else "crossing-index-views",
                    "independent_source": False})
        unique_bytes = body_bytes-sum(b-a for a,b in gaps)
        record = {"kind": "wxapkg", "node": parent, "header_bytes": 14, "reserved_field": reserved,
                  "index_interval": [14, body_start], "index_bytes": index_bytes,
                  "declared_body_bytes": body_bytes, "body_interval": [body_start, len(data)],
                  "index_consumed_exactly": True, "member_count": count, "offset_origin": "start of decoded wxapkg",
                  "all_entry_ranges_valid": True, "unindexed_body_gaps": gaps, "overlap_intervals": overlaps,
                  "entry_views_sum_bytes": sum(x["bytes"] for x in entries), "unique_indexed_body_bytes": unique_bytes,
                  "overlap_pairs": pair_overlaps, "overlap_pair_count": len(pair_overlaps),
                  "entries_are_views_not_independent_sources": True,
                  "entries": entries, "children_read": 0}
        self.containers.append(record)
        for entry in entries:
            origin = {"container": parent, "container_kind": "wxapkg", "index": entry["index"],
                      "decoded_parent_body_interval": [entry["offset"], entry["offset"]+entry["bytes"]]}
            if not self.take_budget(entry["bytes"], depth+1, origin): continue
            self.visit(data[entry["offset"]:entry["offset"]+entry["bytes"]], entry["name"], parent, depth+1, origin)
            record["children_read"] += 1

    def zip(self, data, archive, parent, depth, root):
        members = archive.infolist()
        record = {"kind": "root-APK-ZIP" if root else "nested-ZIP", "node": parent,
                  "member_count": len(members), "declared_decoded_bytes": sum(x.file_size for x in members),
                  "central_directory_start": archive.start_dir, "entries": [], "children_read": 0}
        self.containers.append(record)
        for index, entry in enumerate(members):
            offset = entry.header_offset
            require(offset >= 0 and offset+30 <= len(data), "zip-local-header-bounds")
            header = struct.unpack_from("<I5H3I2H", data, offset)
            sig, ver, flags, method, tm, dt, crc, csize, usize, nlen, xlen = header
            require(sig == 0x04034B50 and method == entry.compress_type and flags == entry.flag_bits, "zip-local-header")
            require(not flags & 1, "zip-encrypted-member")
            start = offset+30+nlen+xlen
            end = start+entry.compress_size
            require(end <= archive.start_dir and start >= offset+30, "zip-compressed-range")
            local_name = data[offset+30:offset+30+nlen].decode("utf-8" if flags&0x800 else "cp437")
            require(local_name == entry.filename, "zip-local-central-name")
            if not flags & 8:
                require((crc,csize,usize) == (entry.CRC,entry.compress_size,entry.file_size), "zip-local-central-crc-size")
            item = {"index": index, "name": entry.filename, "bytes": entry.file_size,
                    "compressed_bytes": entry.compress_size, "crc32": f"{entry.CRC:08x}",
                    "compression_method": entry.compress_type, "flags": entry.flag_bits,
                    "local_header_offset": offset, "compressed_interval": [start,end], "local_header_valid": True}
            record["entries"].append(item)
            origin = {"container": parent, "container_kind": "ZIP", "member_index": index,
                      "local_header_offset": offset, "compressed_interval_in_parent": [start,end],
                      "decoded_offset_origin": 0,
                      "decoded_to_physical_byte_mapping": "direct only for method 0; compressed interval otherwise"}
            if not self.take_budget(entry.file_size, depth+1, origin, root_member=root): continue
            body = archive.read(entry)
            require(len(body) == entry.file_size, "zip-complete-body")
            self.visit(body, entry.filename, parent, depth+1, origin, entry.CRC)
            record["children_read"] += 1
            if root:
                self.root_read_count += 1
                self.root_read_bytes += len(body)

    def run(self):
        data = (ROOT / APK).read_bytes()
        require(len(data) == 48067278 and sha(data) == APK_SHA, "apk-integrity")
        self.inputs.append({"path": APK, "bytes": len(data), "sha256": sha(data), "source_group": "original-APK"})
        scope_rel = "apk-analysis/tsl9-function-hardware/eighty-second-round/SCOPE.md"
        scope = (ROOT / scope_rel).read_bytes()
        self.inputs.append({"path": scope_rel, "bytes": len(scope), "sha256": sha(scope)})
        # Root wire bytes are hashed and scanned too; decoded-body budget counts
        # only members/derived views, not this already retained carrier itself.
        self.scan(data, "apk-wire")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            require(len(archive.infolist()) == EXPECTED_ROOT_COUNT
                    and sum(x.file_size for x in archive.infolist()) == EXPECTED_ROOT_BYTES, "root-inventory")
            self.zip(data, archive, "apk-wire", 0, True)
        require(self.root_remaining == 0 and self.root_read_count == EXPECTED_ROOT_COUNT
                and self.root_read_bytes == EXPECTED_ROOT_BYTES, "root-body-completeness")
        full = [x for x in self.comparisons if x["whole_reference_exact"]]
        informative = [x for x in self.matches if not x["padding_only_low_information"]]
        wx_containers = [x for x in self.containers if x["kind"] == "wxapkg"]
        gzip_containers = [x for x in self.containers if x["kind"] == "gzip"]
        summary = {"schema": "r82-apk-content-v1", "passed": True, "target_ready": False,
            "source_inputs": self.inputs, "root_members_read": self.root_read_count,
            "root_decoded_bytes_read": self.root_read_bytes, "all_root_crc_and_hash_complete": True,
            "nested_member_nodes": len(self.nodes)-self.root_read_count,
            "wx_index_views_sum_bytes": sum(x["entry_views_sum_bytes"] for x in wx_containers),
            "wx_unique_indexed_body_bytes": sum(x["unique_indexed_body_bytes"] for x in wx_containers),
            "wx_overlap_pair_count": sum(x["overlap_pair_count"] for x in wx_containers),
            "gzip_member_nodes": sum(x["children_read"] for x in gzip_containers),
            "gzip_decoded_bytes": sum(m["decoded_bytes"] for x in gzip_containers for m in x["members"]),
            "gzip_all_containers_complete": all(x["complete"] for x in gzip_containers),
            "body_nodes": len(self.nodes), "decoded_budget_used": self.used_decoded,
            "encoded_decoded_bytes": self.encoded_bytes, "max_depth_seen": self.max_depth_seen,
            "parsed_containers": len(self.containers), "canonical_encoded_candidates": len(self.candidates),
            "rejected_encoded_candidates": len(self.invalid), "skipped_or_unsupported_records": len(self.skipped),
            "raw_full_reference_matches": [x for x in full if not x["node"].startswith("e")],
            "decoded_full_reference_matches": [x for x in full if x["node"].startswith("e")],
            "nonuniform_pattern_match_records": len(informative),
            "padding_match_records": len(self.matches)-len(informative),
            "padding_match_positions": sum(x["count"] for x in self.matches if x["padding_only_low_information"]),
            "candidate_comparison_count": len(self.comparisons),
            "body_types": [{"type": k, "count": self.type_counts[k], "bytes": self.type_bytes[k]} for k in sorted(self.type_counts)],
            "budgets": {"single_body_bytes": MAX_BODY, "aggregate_decoded_bytes": MAX_DECODED,
                        "member_count": MAX_MEMBERS, "depth": MAX_DEPTH, "encoded_candidate_count": MAX_ENCODED_CANDIDATES},
            "bounded_conclusion": "No same-image provider established" if not full else "Full-byte candidate(s) require provenance review; no native admission",
            "unknowns": ["Custom/encrypted/obfuscated data and unparsed compression/code semantics are not ruled out.",
                "Only raw bytes, contiguous ASCII hex and canonical standard-base64 tokens are decoded/searched; wrapped/concatenated strings, URL-safe encodings, UTF16 encodings and arbitrary transforms are not exhaustively decoded.",
                "ZIP/wxapkg detection validates a whole decoded body; arbitrary archive carving within a larger custom blob is not exhaustive.",
                "Matching low-entropy padding is not firmware identity; matching informative windows is only a candidate until entire overlap/full reference is compared.",
                "Even a full-byte occurrence would not prove version provenance, actual hardware compatibility or physical address mapping."],
            "prohibited_operations": [], "decoded_payload_values_retained": False,
            "independence": "APK and decoded nested representations remain one original carrier source group; four reference carriers are one retained API capture."}
        return {"summary.json": summary, "member-ledger.json": {"schema":"r82-member-ledger-v1","members":self.nodes},
                "container-ledger.json": {"schema":"r82-container-ledger-v1","containers":self.containers},
                "encoded-candidates.json": {"schema":"r82-encoded-candidates-v1","candidates":self.candidates,"rejected":self.invalid,"skipped":self.skipped},
                "match-evidence.json": {"schema":"r82-match-evidence-v1","patterns":self.patterns,"matches":self.matches,"complete_overlap_comparisons":self.comparisons}}


def main():
    global ROOT
    parser = argparse.ArgumentParser(description="Finite local R82 APK metadata replay; no target execution or network")
    parser.add_argument("--workspace", help="Existing absolute original workspace; no disk search or source copying")
    parser.add_argument("--write", action="store_true", help="Regenerate five owned evidence JSON files before sealing only")
    args = parser.parse_args()
    if args.workspace:
        candidate_root = Path(args.workspace)
        require(candidate_root.is_absolute() and candidate_root.is_dir(), "workspace-must-be-existing-absolute-directory")
        ROOT = candidate_root.resolve(strict=True)
    writing = args.write
    require(not writing or not (HERE/"final-audit.json").exists(), "sealed-evidence-read-only")
    reports = Audit().run()
    for name, obj in reports.items():
        body = encode(obj)
        if writing: (HERE/name).write_bytes(body)
        else: require((HERE/name).read_bytes() == body, "report-mismatch-"+name)
    if (HERE/"final-audit.json").exists():
        seal = json.loads((HERE/"final-audit.json").read_bytes())
        require(seal["passed"] and seal["sealed"] and not seal["target_ready"], "seal-state")
        require({p.name for p in HERE.iterdir() if p.is_file()} == {x["path"] for x in seal["members"]}|{"final-audit.json"}, "seal-file-set")
        for member in seal["members"]:
            body = (HERE/member["path"]).read_bytes()
            require(len(body) == member["bytes"] and sha(body) == member["sha256"], "seal-member-integrity")
    s = reports["summary.json"]
    print(json.dumps({k:s[k] for k in ["passed","target_ready","root_members_read","root_decoded_bytes_read","nested_member_nodes","decoded_budget_used","canonical_encoded_candidates","skipped_or_unsupported_records","nonuniform_pattern_match_records","candidate_comparison_count"]}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"passed": False, "error_class": type(error).__name__,
                          "code": str(error) if type(error) is ValueError else "host-check-failed"}))
        sys.exit(1)
