"""Independent ELF32/RELA inspection; never runs producer/compiler/linker/target."""
import argparse
import collections
import hashlib
import json
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
ROOT = W / "experiments/tsl9-v4160-startup"
RECEIPT = ROOT / "build/version-literal-extension-e18f9d93ea074c468930b7192aeeb65d/verification.json"
RECEIPT_SHA = "c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf"
NAME = "__tsl9v4160_address_1ab1c"
SECTION = ".rodata.tsl9v4160.version_literal_1ab1c"
VA = 0x1AB1C
LITERAL = b"CH32V20x_BLE_LIB_V1.3\0"


def digest(value):
    return hashlib.sha256(value).hexdigest()


def file_sha(path):
    return digest(Path(path).read_bytes())


def load(path):
    return json.loads(Path(path).read_bytes())


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def relative(path):
    return Path(path).resolve().relative_to(W).as_posix()


def elf(path):
    raw = Path(path).read_bytes()
    assert raw[:7] == b"\x7fELF\x01\x01\x01", "ELF32 little endian"
    assert struct.unpack_from("<H", raw, 18)[0] == 243, "EM_RISCV"
    kind = struct.unpack_from("<H", raw, 16)[0]
    assert kind in (1, 2), "ET_REL or ET_EXEC only"
    shoff = struct.unpack_from("<I", raw, 32)[0]
    shentsize, shnum, shstr = struct.unpack_from("<HHH", raw, 46)
    assert shentsize == 40 and shnum and shoff + 40 * shnum <= len(raw)
    rows = [struct.unpack_from("<10I", raw, shoff + 40 * i) for i in range(shnum)]
    assert shstr < shnum
    names = raw[rows[shstr][4]:rows[shstr][4] + rows[shstr][5]]
    def string(table, at):
        assert at < len(table)
        return table[at:table.index(0, at)].decode("utf-8")
    sections = []
    for index, row in enumerate(rows):
        name_at, stype, flags, address, offset, size, link, info, align, entsize = row
        assert stype == 8 or offset + size <= len(raw)
        sections.append(dict(index=index, name=string(names, name_at), type=stype, flags=flags,
                             address=address, offset=offset, size=size, link=link, info=info,
                             align=align, entsize=entsize, data=b"" if stype == 8 else raw[offset:offset + size]))
    tables = [s for s in sections if s["type"] == 2]
    assert len(tables) == 1
    table = tables[0]
    assert table["entsize"] == 16 and table["size"] % 16 == 0
    strings = sections[table["link"]]["data"]
    symbols = []
    for index, offset in enumerate(range(0, table["size"], 16)):
        at, value, size, info, other, section = struct.unpack_from("<IIIBBH", table["data"], offset)
        assert section < shnum or section >= 0xFF00
        symbols.append(dict(index=index, name=string(strings, at), value=value, size=size,
                            info=info, bind=info >> 4, type=info & 15, other=other, section=section,
                            file_offset=table["offset"] + offset))
    relas = []
    for sec in sections:
        if sec["type"] != 4:
            continue
        assert sec["link"] == table["index"] and sec["entsize"] == 12 and sec["size"] % 12 == 0
        assert sec["info"] < shnum
        source = sections[sec["info"]]
        for offset in range(0, sec["size"], 12):
            at, info, addend = struct.unpack_from("<IIi", sec["data"], offset)
            assert info >> 8 < len(symbols) and at < source["size"]
            relas.append(dict(section=source["name"], offset=at, type=info & 255,
                              symbol=symbols[info >> 8], addend=addend))
    return dict(raw=raw, kind=kind, shoff=shoff, sections=sections,
                byname={s["name"]: s for s in sections}, symbols=symbols, relas=relas)


def allocated(e):
    return {s["name"]: s for s in e["sections"] if s["flags"] & 2 and s["size"]}


def named(e, name):
    rows = [s for s in e["symbols"] if s["name"] == name]
    assert len(rows) == 1, "unique named symbol: " + name
    return rows[0]


def und(e):
    return {s["name"] for s in e["symbols"] if s["name"] and s["section"] == 0}


def symbol_key(e, s):
    section = e["sections"][s["section"]]["name"] if 0 < s["section"] < 0xFF00 else "#" + str(s["section"])
    return (s["name"], section, s["value"], s["size"], s["info"], s["other"])


def symbol_counter(e, exclude=()):
    return collections.Counter(symbol_key(e, s) for s in e["symbols"] if s["name"] not in exclude)


def norm(e, relocation, allocations, addresses):
    s = relocation["symbol"]
    if s["section"] == 0:
        base = addresses[s["name"]] if s["name"] else 0
    elif s["section"] == 0xFFF1:
        base = s["value"]
    else:
        base = allocations[e["sections"][s["section"]]["name"]]["originalVA"] + s["value"]
    return (base + relocation["addend"]) & 0xFFFFFFFF


def semantic_counter(e, allocations, addresses):
    return collections.Counter((r["section"], r["offset"], r["type"], norm(e, r, allocations, addresses)) for r in e["relas"])


def role_counter(e, exclude=()):
    return collections.Counter((r["section"], r["offset"], r["type"], symbol_key(e, r["symbol"]), r["addend"])
                               for r in e["relas"] if r["symbol"]["name"] not in exclude)


def literal_gate(e, linked=False):
    sec = e["byname"][SECTION]
    s = named(e, NAME)
    assert (sec["type"], sec["flags"], sec["size"], sec["align"]) == (1, 2, 22, 1), "true ALLOC-only PROGBITS22"
    assert sec["data"] == LITERAL, "literal original bytes and NUL"
    assert (s["section"], s["info"], s["other"], s["size"], s["value"]) == (sec["index"], 0x11, 0, 22, VA if linked else 0), "true section-relative GLOBAL OBJECT22/default visibility"
    if linked:
        assert sec["address"] == VA, "actual numeric witness address"


def expected_countercase(e, case):
    data = bytearray(e["raw"])
    sec = e["byname"][SECTION]
    at = named(e, NAME)["file_offset"]
    if case == "ABS_same_numeric":
        struct.pack_into("<H", data, at + 14, 0xFFF1)
        struct.pack_into("<I", data, at + 4, VA)
    elif case == "FUNC_type": data[at + 12] = 0x12
    elif case == "size21": struct.pack_into("<I", data, at + 8, 21)
    elif case == "offset1": struct.pack_into("<I", data, at + 4, 1)
    elif case == "local_binding": data[at + 12] = 1
    elif case == "wrong_byte": data[sec["offset"] + 20] ^= 1
    elif case == "missing_NUL": data[sec["offset"] + 21] = 1
    elif case == "writable_section":
        struct.pack_into("<I", data, e["shoff"] + 40 * sec["index"] + 8, 3)
    elif case == "wrong_section":
        other = next(s for s in e["sections"] if s["flags"] == 2 and s["size"] and s["name"] != SECTION)
        struct.pack_into("<H", data, at + 14, other["index"])
    elif case == "hidden_visibility": data[at + 13] = 2
    else: raise AssertionError("unknown actual countercase")
    return bytes(data)


def own_low_check(e, allocations, addresses):
    hi = {allocations[r["section"]]["originalVA"] + r["offset"]: r for r in e["relas"] if r["type"] == 23}
    low = [r for r in e["relas"] if r["type"] in (24, 25)]
    for r in low:
        s = r["symbol"]
        assert 0 < s["section"] < 0xFF00, "LOW must reference real own-HI section"
        target = norm(e, r, allocations, addresses)
        assert target in hi, "LOW points at an actual HI relocation"
        assert e["sections"][s["section"]]["name"] == hi[target]["section"], "LOW owner section is HI storage"
    return len(hi), len(low)


def derive():
    assert file_sha(RECEIPT) == RECEIPT_SHA
    report = load(RECEIPT)
    assert report["passed"] and report["schema"] == "ID2966-version-literal-native-extension-v1"
    baseline_path = Path(report["baseline_receipt"])
    assert file_sha(baseline_path) == report["baseline_receipt_sha256"]
    baseline = load(baseline_path)
    assert baseline["passed"] and len(baseline["allocations"]) == 640
    pins = {}
    for name, expected in report["source_files"].items():
        actual = file_sha(ROOT / name)
        assert actual == expected, "producer/baseline source pin: " + name
        pins[relative(ROOT / name)] = actual
    firmware = W / "exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
    raw = firmware.read_bytes()
    assert digest(raw) == report["firmware_sha256"] == "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
    assert len(raw) == 76800 and raw[VA - 0x8000:VA - 0x8000 + 22] == LITERAL
    proof_path = Path(report["independent_literal_proof"])
    assert file_sha(proof_path) == report["independent_literal_proof_sha256"] == "e396fd95376f501547fc015cb7a39b9d26ae6e029f6053a73aab49aab913a0d7"
    proof_seal_path = proof_path.parent / "final-audit.json"
    assert file_sha(proof_seal_path) == "8c0cc78ad80e480acf9f0e131782e6f7d00aa17e46664a0b096da99c0a693d50"
    proof_seal = load(proof_seal_path)
    assert proof_seal["passed"] and proof_seal["sealed"]
    for row in proof_seal["members"]:
        p = (proof_path.parent / row["path"]).resolve()
        assert p.is_relative_to(proof_path.parent.resolve()) and len(p.read_bytes()) == row["bytes"] and file_sha(p) == row["sha256"]
    modes = {}
    for mode in ("c", "cpp"):
        current = report["modes"][mode]
        old_path = Path(baseline["modes"][mode]["integrated_object"])
        new_path = Path(current["integrated_object"])
        old = elf(old_path)
        new = elf(new_path)
        witness_path = new_path.parent / "ADDRESS-WITNESS-ONLY.elf"
        witness = elf(witness_path)
        old_witness_path = old_path.parent / "ADDRESS-WITNESS-ONLY.elf"
        old_witness = elf(old_witness_path)
        assert file_sha(old_path) == baseline["modes"][mode]["integrated_sha256"] == "65eb6581e6855ad15771fd3d0348c9d192de19253dbde46f94a7c3a962db03d7"
        assert file_sha(old_witness_path) == baseline["modes"][mode]["numeric_witness_sha256"] == "06d6ebd4f3fd889d24248624ff6e7d7ab2927817dcc6e7c0730b8d768d196ed8"
        assert file_sha(new_path) == current["integrated_sha256"]
        assert file_sha(witness_path) == current["numeric_witness_sha256"]
        assert (old["kind"], new["kind"], witness["kind"]) == (1, 1, 2)
        old_alloc = allocated(old)
        new_alloc = allocated(new)
        assert len(old_alloc) == 640 and len(new_alloc) == 641
        assert set(old_alloc) == set(baseline["allocations"]) and set(new_alloc) == set(report["allocations"])
        assert set(new_alloc) - set(old_alloc) == {SECTION}
        for name, before in old_alloc.items():
            after = new_alloc[name]
            assert all(before[k] == after[k] for k in ("type", "flags", "size", "align", "data")), "preserved old allocation: " + name
        literal_gate(new)
        literal_gate(witness, True)
        unit = elf(new_path.parent / "version-literal.o")
        literal_gate(unit)
        assert len(allocated(unit)) == 1 and not und(unit) and not unit["relas"]
        assert und(new) == und(old) - {NAME} and len(und(old)) == 31 and len(und(new)) == 30
        assert named(old, NAME)["info"] == 0x10 and named(old, NAME)["section"] == 0
        old_symbols = symbol_counter(old, (NAME,))
        new_symbols = symbol_counter(new, (NAME,))
        assert not old_symbols - new_symbols, "all old global/local/file/SECTION symbol identities retained"
        assert not role_counter(old, (NAME,)) - role_counter(new, (NAME,))
        assert role_counter(old, (NAME,)) == role_counter(new, (NAME,)), "all other relocation symbol roles unchanged"
        old_globals = collections.Counter(symbol_key(old, s) for s in old["symbols"] if s["bind"] != 0 and s["name"] != NAME)
        new_globals = collections.Counter(symbol_key(new, s) for s in new["symbols"] if s["bind"] != 0 and s["name"] != NAME)
        assert old_globals == new_globals, "all noncanonical global/weak/UND roles preserved"
        addresses = {name: named(old_witness, name)["value"] for name in und(old)}
        assert addresses[NAME] == VA
        old_semantic = semantic_counter(old, baseline["allocations"], addresses)
        new_semantic = semantic_counter(new, report["allocations"], addresses)
        assert len(old["relas"]) == len(new["relas"]) == 8107 and old_semantic == new_semantic
        assert own_low_check(old, baseline["allocations"], addresses) == own_low_check(new, report["allocations"], addresses)
        canonical = [r for r in new["relas"] if r["symbol"]["name"] == NAME]
        assert len(canonical) == 1
        r = canonical[0]
        assert r["type"] == 23 and r["addend"] == 0 and report["allocations"][r["section"]]["originalVA"] + r["offset"] == 0x199FC
        for name, row in report["allocations"].items():
            sec = witness["byname"][name]
            assert sec["address"] == row["originalVA"] and sec["size"] == row["bytes"]
            if row["kind"] != "RAM":
                start = row["originalVA"] - 0x8000
                assert 0 <= start and start + row["bytes"] <= len(raw)
                assert sec["data"] == raw[start:start + row["bytes"]], "all witness bytes original: " + name
            if name in old_alloc:
                before = old_witness["byname"][name]
                assert all(before[k] == sec[k] for k in ("address", "size", "type", "flags", "align", "data")), "old numeric witness unchanged: " + name
        assert witness["byname"][SECTION]["address"] + witness["byname"][SECTION]["size"] == 0x1AB32
        assert not any(s["address"] < 0x1AB34 and 0x1AB32 < s["address"] + s["size"] for s in allocated(witness).values()), "two-byte suffix gap remains unallocated"
        strict_path = new_path.parent / "strict-incomplete.elf"
        strict_log = (new_path.parent / "strict-final-link.log").read_bytes()
        errors = set(re.findall(rb"undefined symbol: (\w+)", strict_log))
        assert not strict_path.exists() and errors == {n.encode() for n in und(new)}
        cases = []
        for row in current["actual_countercases"]:
            path = Path(row["path"])
            assert file_sha(path) == row["sha256"] and row["rejected"]
            bad = elf(path)
            assert bad["raw"] == expected_countercase(new, row["case"]), "only claimed exact mutation: " + row["case"]
            try:
                literal_gate(bad)
            except AssertionError as error:
                failure = str(error)
            else:
                raise AssertionError("independent predicate accepted actual fixture: " + row["case"])
            differences = [i for i, (a, b) in enumerate(zip(new["raw"], bad["raw"])) if a != b]
            assert len(new["raw"]) == len(bad["raw"]) and differences
            cases.append(dict(case=row["case"], path=relative(path), sha256=row["sha256"],
                              changed_byte_offsets=differences, independently_rejected=True, failure=failure))
        assert len(cases) == 10 and len({x["case"] for x in cases}) == 10
        code = sum(s["size"] for s in new_alloc.values() if s["flags"] & 4)
        ro = sum(s["size"] for s in new_alloc.values() if not s["flags"] & 4 and not s["flags"] & 1)
        actual_alloc_symbols = [s for s in new["symbols"] if 0 < s["section"] < 0xFF00 and new["sections"][s["section"]]["flags"] & 2]
        old_alloc_symbols = [s for s in old["symbols"] if 0 < s["section"] < 0xFF00 and old["sections"][s["section"]]["flags"] & 2]
        modes[mode] = dict(passed=True, object_sha256=file_sha(new_path), witness_sha256=file_sha(witness_path),
                           old_allocation_sections=len(old_alloc), allocation_sections=len(new_alloc),
                           old_semantic_relocations=sum(old_semantic.values()), semantic_relocations=sum(new_semantic.values()),
                           preserved_old_symbol_occurrences=sum(old_symbols.values()),
                           old_allocated_globals=sum(s["bind"] != 0 for s in old_alloc_symbols),
                           old_allocated_locals=sum(s["bind"] == 0 for s in old_alloc_symbols),
                           allocated_globals=sum(s["bind"] != 0 for s in actual_alloc_symbols),
                           allocated_locals=sum(s["bind"] == 0 for s in actual_alloc_symbols),
                           code_bytes=code, RO_bytes=ro, UND_before=len(und(old)), UND_after=len(und(new)),
                           other_UND_types_metadata_preserved=True, strict_missing_fatal_no_ELF=True,
                           HI_and_own_LOW_counts=own_low_check(new, report["allocations"], addresses),
                           canonical_reference=dict(source_PC=0x199FC, type=23, addend=0),
                           actual_countercases=cases, strict_log_sha256=digest(strict_log))
    assert modes["c"]["object_sha256"] == modes["cpp"]["object_sha256"]
    assert modes["c"]["witness_sha256"] == modes["cpp"]["witness_sha256"]
    return dict(schema="ID2966-version-literal-independent-stage-review-v1", passed=True, blocking_findings=[],
                receipt=relative(RECEIPT), receipt_sha256=RECEIPT_SHA,
                baseline_receipt=relative(baseline_path), baseline_receipt_sha256=file_sha(baseline_path),
                source_files=pins, independent_literal_proof=relative(proof_path),
                independent_literal_proof_sha256=file_sha(proof_path), modes=modes,
                counts={k:modes["c"][k] for k in ("old_allocation_sections", "allocation_sections", "old_semantic_relocations", "semantic_relocations", "old_allocated_globals", "allocated_globals", "old_allocated_locals", "allocated_locals", "code_bytes", "RO_bytes", "UND_before", "UND_after")},
                new_literal=dict(name=NAME, originalVA=VA, bytes=22, sha256=digest(LITERAL),
                                 ELF_type="GLOBAL OBJECT22/default visibility/own RO section", end_exclusive=0x1AB32,
                                 original_C_object_extent_proved=False, resident_maximum_read_extent_proved=False),
                review_coverage=dict(old_allocation_bytes_type_flags_alignment=True,
                                     all_old_symbol_occurrences_including_locals_SECTION_bind_other=True,
                                     semantic_RELA_multiset_and_other_symbol_roles=True,
                                     HI_own_LOW_actual_section_targets=True,
                                     all_original_numeric_witness_bytes=True,
                                     C_CPP_byteequal=True),
                limits=dict(original_resident_identity_proved=False, ABI_proved=False, numeric_witness_only=True,
                            target_executed=False, compiler_or_producer_executed_by_reviewer=False,
                            native_BIN=False, hardware=False, OTA_verified=False))


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = derive()
    data = encoded(report)
    if args.write:
        assert not (HERE / "final-audit.json").exists()
        with (HERE / "review.json").open("xb") as handle:
            handle.write(data)
    else:
        assert (HERE / "review.json").read_bytes() == data, "byte-exact review replay"
        if (HERE / "final-audit.json").exists():
            seal = load(HERE / "final-audit.json")
            assert seal["passed"] and seal["sealed"] and seal["review_sha256"] == digest(data)
            for row in seal["members"]:
                assert Path(row["path"]).name == row["path"]
                p = HERE / row["path"]
                assert p.stat().st_size == row["bytes"] and file_sha(p) == row["sha256"]
    print(json.dumps(dict(passed=True, mode="write" if args.write else "check", counts=report["counts"],
                         actual_countercases_per_language=len(report["modes"]["c"]["actual_countercases"])), indent=2))


if __name__ == "__main__":
    main()
