"""Strict, bounded Intel HEX reader. Pure host data parsing; no target execution."""
import hashlib
import re

MAX_SOURCE_BYTES = 16 * 1024 * 1024
MAX_RECORDS = 100000
MAX_DATA_BYTES = 16 * 1024 * 1024


class HexError(ValueError):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse(raw):
    if not raw or len(raw) > MAX_SOURCE_BYTES:
        raise HexError("source size outside bounded policy")
    if b"\r" in raw.replace(b"\r\n", b""):
        raise HexError("bare CR line ending")
    physical_lines = raw.split(b"\n")
    if physical_lines[-1] == b"":
        physical_lines.pop()
    lines = [x[:-1] if x.endswith(b"\r") else x for x in physical_lines]
    if not lines or len(lines) > MAX_RECORDS:
        raise HexError("record count outside bounded policy")
    base = 0
    eof = False
    memory = {}
    records = []
    starts = {}
    type_counts = {}
    source_offset = 0
    for line_no, line in enumerate(lines, 1):
        if eof:
            raise HexError(f"line {line_no}: record after EOF")
        if not re.fullmatch(rb":[0-9A-Fa-f]+", line) or (len(line) - 1) % 2:
            raise HexError(f"line {line_no}: noncanonical record syntax")
        record = bytes.fromhex(line[1:].decode("ascii"))
        if len(record) < 5:
            raise HexError(f"line {line_no}: record too short")
        count, address, kind = record[0], int.from_bytes(record[1:3], "big"), record[3]
        if len(record) != count + 5:
            raise HexError(f"line {line_no}: byte count mismatch")
        if sum(record) & 255:
            raise HexError(f"line {line_no}: checksum mismatch")
        data = record[4:-1]
        before = base
        row = {"line": line_no, "type": kind, "offset": address,
               "data_bytes": count, "line_sha256": sha(line),
               "checksum": record[-1], "checksum_valid": True,
               "base_before": before, "source_byte_offset": source_offset,
               "source_record_ASCII_bytes": len(line),
               "source_line_ending_bytes": len(physical_lines[line_no - 1]) - len(line)
               + int(line_no < len(lines) or raw.endswith(b"\n"))}
        if kind == 0:
            if address + count > 0x10000:
                raise HexError(f"line {line_no}: data crosses 16-bit offset boundary")
            absolute = base + address
            if absolute + count > 0x100000000:
                raise HexError(f"line {line_no}: address overflow")
            if len(memory) + count > MAX_DATA_BYTES:
                raise HexError(f"line {line_no}: data budget exceeded")
            for index, value in enumerate(data):
                position = absolute + index
                if position in memory:
                    raise HexError(f"line {line_no}: overlapping address 0x{position:X}")
                memory[position] = value
            row.update(absolute_start=absolute, absolute_end_exclusive=absolute + count,
                       data_sha256=sha(data))
        elif kind == 1:
            if count or address:
                raise HexError(f"line {line_no}: malformed EOF")
            eof = True
        elif kind in (2, 4):
            if count != 2 or address:
                raise HexError(f"line {line_no}: malformed extended address")
            base = int.from_bytes(data, "big") << (4 if kind == 2 else 16)
            row["extended_value"] = int.from_bytes(data, "big")
        elif kind in (3, 5):
            if count != 4 or address or kind in starts:
                raise HexError(f"line {line_no}: malformed or duplicate start record")
            entry = ((int.from_bytes(data[:2], "big") << 4) + int.from_bytes(data[2:], "big")
                     if kind == 3 else int.from_bytes(data, "big"))
            if starts and entry not in (x["entry_address"] for x in starts.values()):
                raise HexError(f"line {line_no}: conflicting start records")
            start = {"type": kind, "line": line_no, "entry_address": entry}
            if kind == 3:
                start.update(CS=int.from_bytes(data[:2], "big"), IP=int.from_bytes(data[2:], "big"))
            starts[kind] = start
            row["start_address"] = start
        else:
            raise HexError(f"line {line_no}: unsupported record type {kind}")
        row["base_after"] = base
        records.append(row)
        source_offset += len(physical_lines[line_no - 1]) + int(line_no < len(lines) or raw.endswith(b"\n"))
        type_counts[str(kind)] = type_counts.get(str(kind), 0) + 1
    if not eof:
        raise HexError("missing EOF")
    assert source_offset == len(raw)
    segments = []
    for address in sorted(memory):
        if not segments or address != segments[-1][0] + len(segments[-1][1]):
            segments.append((address, bytearray()))
        segments[-1][1].append(memory[address])
    return {"records": records, "type_counts": type_counts,
            "starts": list(starts.values()), "segments": [(a, bytes(d)) for a, d in segments]}


def make_record(kind, address=0, data=b""):
    r = bytes([len(data)]) + address.to_bytes(2, "big") + bytes([kind]) + data
    return b":" + (r + bytes([-sum(r) & 255])).hex().upper().encode("ascii")


def self_test():
    def source(*rows):
        return b"\n".join(rows) + b"\n"
    eof = make_record(1)
    positive = [
        source(make_record(0, 2, b"ab"), eof),
        source(make_record(2, data=b"\x40\x00"), make_record(0, 0, b"ab"), make_record(3, data=b"\x40\x00\0\0"), eof),
        source(make_record(4, data=b"\0\x04"), make_record(0, 0, b"ab"), make_record(5, data=b"\0\x04\0\0"), eof),
        source(make_record(0, 5, b"b"), make_record(0, 1, b"a"), eof),
        source(make_record(3, data=b"\0\x01\0\0"), make_record(5, data=b"\0\0\0\x10"), eof),
        source(make_record(0, 2, b"ab"), eof).replace(b"\n", b"\r\n"),
        source(make_record(4, data=b"\0\x04"), make_record(0, 0, b"a"),
               make_record(2, data=b"\0\x10"), make_record(0, 0, b"b"), eof),
        source(make_record(4, data=b"\xff\xff"), make_record(0, 0xFFFF, b"a"), eof),
        source(make_record(0, 0, b""), eof),
    ]
    for value in positive:
        parse(value)
    assert parse(positive[3])["segments"] == [(1, b"a"), (5, b"b")]
    assert parse(positive[6])["segments"] == [(0x100, b"b"), (0x40000, b"a")]
    assert parse(positive[7])["segments"] == [(0xFFFFFFFF, b"a")]
    valid = source(make_record(0, 0, b"a"), eof)
    negative = {
        "bad_checksum": valid.replace(b"61", b"62", 1),
        "bad_count": valid.replace(b":01", b":02", 1),
        "unknown_type": source(make_record(6), eof),
        "after_EOF": source(eof, make_record(0, 0, b"a")),
        "missing_EOF": source(make_record(0, 0, b"a")),
        "malformed_EOF": source(make_record(1, 1)),
        "malformed_type02": source(make_record(2, data=b"a"), eof),
        "type02_bad_address": source(make_record(2, 1, b"\0\1"), eof),
        "malformed_type04": source(make_record(4, 1, b"\0\1"), eof),
        "type04_bad_count": source(make_record(4, data=b"a"), eof),
        "malformed_start03": source(make_record(3, data=b"abc"), eof),
        "start03_bad_address": source(make_record(3, 1, b"abcd"), eof),
        "malformed_start05": source(make_record(5, 1, b"abcd"), eof),
        "start05_bad_count": source(make_record(5, data=b"abc"), eof),
        "duplicate_start": source(make_record(3, data=b"\0" * 4), make_record(3, data=b"\0" * 4), eof),
        "conflicting_starts": source(make_record(3, data=b"\0" * 4), make_record(5, data=b"\0\0\0\1"), eof),
        "identical_overlap": source(make_record(0, 0, b"a"), make_record(0, 0, b"a"), eof),
        "conflicting_overlap": source(make_record(0, 0, b"a"), make_record(0, 0, b"b"), eof),
        "offset_straddle": source(make_record(0, 0xFFFF, b"ab"), eof),
        "blank_line": b"\n" + eof,
        "spaces": valid.replace(b":", b": ", 1),
        "BOM": b"\xef\xbb\xbf" + valid,
        "bare_CR": valid.replace(b"\n", b"\r"),
        "nonhex": valid.replace(b":01", b":GG", 1),
        "odd_hex": b":0\n" + eof,
    }
    for name, value in negative.items():
        try:
            parse(value)
        except HexError:
            continue
        raise AssertionError("negative unexpectedly accepted: " + name)
    return {"positive_cases": len(positive), "negative_cases": len(negative),
            "all_rejected": True, "negative_names": list(negative)}
