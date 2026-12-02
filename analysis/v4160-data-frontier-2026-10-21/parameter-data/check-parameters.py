"""Source-bound static parameter-sequence contract, with no target execution."""
import argparse
import hashlib
import json
import runpy
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
ROOT = W / "experiments/tsl9-v4160-startup"
RECEIPT = ROOT / "build/version-literal-extension-e18f9d93ea074c468930b7192aeeb65d/verification.json"
RECEIPT_SHA = "c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf"
READER = W / "apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py"
READER_SHA = "735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a"
SOURCES = [(0x1A430, 17, 0xEFAC), (0x1A454, 17, 0xEFEE), (0x1A478, 53, 0xEFF8)]
FW_SHA = "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"


def sha(value):
    return hashlib.sha256(value).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def read_json(path):
    return json.loads(Path(path).read_bytes())


def relative(path):
    return Path(path).resolve().relative_to(W).as_posix()


def sx(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def raw_predicate(raw):
    def h(pc): return int.from_bytes(raw[pc-0x8000:pc-0x8000+2], "little")
    def u(pc): return int.from_bytes(raw[pc-0x8000:pc-0x8000+4], "little")
    def i(pc):
        value = u(pc)
        return value & 127, (value >> 7) & 31, (value >> 12) & 7, (value >> 15) & 31, sx(value >> 20, 12)
    def s(pc):
        value = u(pc)
        return value & 127, (value >> 12) & 7, (value >> 15) & 31, (value >> 20) & 31, sx(((value >> 25) << 5) | ((value >> 7) & 31), 12)
    def pair(pc, low):
        value = u(pc)
        assert value & 127 == 0x17
        reg = (value >> 7) & 31
        if u(low) & 127 == 0x23:
            op, funct, base, data, imm = s(low)
            assert base == reg
        else:
            op, rd, funct, base, imm = i(low)
            assert base == reg
        return (pc + sx(value & 0xFFFFF000, 32) + imm) & 0xFFFFFFFF
    def ci(pc):
        value = h(pc)
        assert value & 3 == 1 and value >> 13 == 2
        return (value >> 7) & 31, sx(((value >> 2) & 31) | (((value >> 12) & 1) << 5), 6)
    def cj(pc):
        value = h(pc)
        assert value & 3 == 1 and value >> 13 == 5
        imm = (((value >> 12) & 1) << 11) | (((value >> 11) & 1) << 4) | (((value >> 9) & 3) << 8)
        imm |= (((value >> 8) & 1) << 10) | (((value >> 7) & 1) << 6) | (((value >> 6) & 1) << 7)
        imm |= (((value >> 3) & 7) << 1) | (((value >> 2) & 1) << 5)
        return pc + sx(imm, 12)
    for base, count, pc in SOURCES:
        assert pair(pc, pc + 4) == base and i(pc + 4)[:4] == (0x13, 15, 0, 15), "canonical pointer materialization"
    assert pair(0xEFB4, 0xEFB8) == pair(0xF000, 0xF004) == 0x2000BF88
    assert s(0xEFB8)[:4] == s(0xF004)[:4] == (0x23, 2, 14, 15)
    assert ci(0xEFBC) == (15, 17) and i(0xF008) == (0x13, 15, 0, 0, 53), "selected 17/17/53 limits"
    assert cj(0xEFF6) == 0xEFB4 and cj(0xF00C) == 0xEFBE
    assert pair(0xEFC2, 0xEFC6) == 0x2000BF86 and s(0xEFC6)[:4] == (0x23, 1, 14, 15)
    assert pair(0xEFCA, 0xEFCE) == 0x2000BF84 and s(0xEFCE)[:4] == (0x23, 1, 15, 0)
    assert pair(0xEE3C, 0xEE40) == 0x2000BF84 and i(0xEE40)[:4] == (3, 15, 5, 15), "U16 sampled index"
    assert pair(0xEE44, 0xEE48) == 0x2000BF86 and i(0xEE48)[:4] == (3, 14, 5, 14), "U16 sampled limit"
    assert pair(0xEE4C, 0xEE50) == 0x2000BF84 and i(0xEE50)[:4] == (0x13, 8, 0, 8)
    branch = u(0xEE54)
    assert branch & 127 == 0x63 and (branch >> 12) & 7 == 6 and (branch >> 15) & 31 == 15 and (branch >> 20) & 31 == 14, "unsigned index < limit"
    imm = (((branch >> 31) & 1) << 12) | (((branch >> 7) & 1) << 11) | (((branch >> 25) & 63) << 5) | (((branch >> 8) & 15) << 1)
    assert 0xEE54 + sx(imm, 13) == 0xEE7E
    lw = h(0xEE7E)
    lw_imm = (((lw >> 10) & 7) << 3) | (((lw >> 6) & 1) << 2) | (((lw >> 5) & 1) << 6)
    assert lw & 3 == 0 and lw >> 13 == 2 and 8 + ((lw >> 2) & 7) == 14 and 8 + ((lw >> 7) & 7) == 8 and lw_imm == 4, "fresh table pointer LW"
    shift = h(0xEE80)
    assert shift & 3 == 2 and shift >> 13 == 0 and (shift >> 7) & 31 == 15 and ((shift >> 2) & 31) == 1, "index scaled by two"
    add = h(0xEE84)
    assert add & 3 == 2 and add >> 12 == 9 and (add >> 7) & 31 == 15 and (add >> 2) & 31 == 14
    assert i(0xEE86) == (3, 12, 5, 15, 0), "U16 source read"
    assert i(0xEE68) == (3, 15, 5, 8, 0), "counter reread after scheduling"
    assert pair(0xEE72, 0xEE76) == 0x2000BF84 and s(0xEE76)[:4] == (0x23, 1, 14, 15)
    assert pair(0xEE8C, 0xEE90) == 0xEE30 and ci(0xEE82) == (13, 0) and ci(0xEE8A) == (11, 0)
    call = u(0xEE94)
    assert call & 127 == 0x6F and (call >> 7) & 31 == 1
    imm = (((call >> 31) & 1) << 20) | (((call >> 21) & 1023) << 1) | (((call >> 20) & 1) << 11) | (((call >> 12) & 255) << 12)
    assert 0xEE94 + sx(imm, 21) == 0x9124
    assert pair(0xF0BC, 0xF0C0) == 0x2000BF84 and ci(0xF0B8) == (12, 12) and ci(0xF0BA) == (11, 0), "opaque state argument extent parameter"
    assert u(0xF0B0) == 0x000407B7 and i(0xF0B4) == (3, 6, 2, 15, 72)
    jr = h(0xF0C4)
    assert jr & 3 == 2 and jr >> 12 == 8 and (jr >> 7) & 31 == 6 and (jr >> 2) & 31 == 0
    # Preserve the exact source operands of the scheduler's nonzero conversion.
    assert h(0x9192) == 0x89B2 and u(0x91D0) == 0x3E800793 and u(0x91D4) == 0x02F98633
    assert u(0x91DA) == 0x27100793 and u(0x91E0) == 0x02F65633 and h(0x922C) == 0x4FBC
    return True


def derive():
    assert sha(RECEIPT.read_bytes()) == RECEIPT_SHA
    receipt = read_json(RECEIPT)
    assert receipt["passed"] and len(receipt["allocations"]) == 641
    firmware = W / "exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
    raw = firmware.read_bytes()
    assert len(raw) == 76800 and sha(raw) == FW_SHA
    assert raw_predicate(raw)
    assert sha(READER.read_bytes()) == READER_SHA
    metadata = runpy.run_path(str(READER), run_name="sealed_ELF_reader_only")
    snapshots = {}
    instruction_map = {}
    for filename in ("raw-contexts.json", "callee-contexts.json"):
        data = (HERE / filename).read_bytes()
        j = json.loads(data)
        assert j["firmware_sha256"] == FW_SHA and j["target_executed"] is False
        for context in j["contexts"]:
            cursor = context["start"]
            for op in context["instructions"]:
                assert op["addr"] == cursor and op["size"] in (2, 4)
                expected = raw[cursor - 0x8000:cursor - 0x8000 + op["size"]]
                assert bytes.fromhex(op["bytes"]) == expected
                assert op["size"] == (4 if int.from_bytes(expected[:2], "little") & 3 == 3 else 2)
                instruction_map[cursor] = {"PC": cursor, "bytes": op["bytes"], "opcode": op["opcode"]}
                cursor += op["size"]
            assert cursor == context["start"] + context["bytes"]
        snapshots[filename] = sha(data)
    mode_results = {}
    parameter_rows = None
    for mode in ("c", "cpp"):
        row = receipt["modes"][mode]
        obj_path = Path(row["integrated_object"])
        witness_path = obj_path.parent / "ADDRESS-WITNESS-ONLY.elf"
        assert sha(obj_path.read_bytes()) == row["integrated_sha256"]
        assert sha(witness_path.read_bytes()) == row["numeric_witness_sha256"]
        obj, witness = metadata["elf"](obj_path), metadata["elf"](witness_path)
        assert len(metadata["allocated"](obj)) == 641 and len(obj["relas"]) == 8107 and len(metadata["und"](obj)) == 30
        addresses = {n: metadata["named"](witness, n)["value"] for n in metadata["und"](obj)}
        relas = [{"source_PC": receipt["allocations"][r["section"]]["originalVA"] + r["offset"],
                  "type": r["type"], "target": metadata["norm"](obj, r, receipt["allocations"], addresses),
                  "symbol": r["symbol"]["name"], "addend": r["addend"]} for r in obj["relas"]]
        guard_refs = [r for r in relas if r["type"] in (16, 17, 18, 19, 44, 45, 35) and 0xEE30 <= r["target"] < 0xEE9A]
        assert {(r["source_PC"], r["target"], r["type"]) for r in guard_refs} == {(0xEE54, 0xEE7E, 16), (0xEE98, 0xEE68, 45)}
        state_his = [r for r in relas if r["type"] == 23 and 0x2000BF84 <= r["target"] < 0x2000BF90]
        parameters = []
        for base, count, high_pc in SOURCES:
            name = "__tsl9v4160_address_" + format(base, "x")
            sym = metadata["named"](obj, name)
            assert (sym["section"], sym["info"], sym["other"], sym["value"], sym["size"]) == (0, 0x10, 0, 0, 0)
            references = [r for r in relas if r["symbol"] == name]
            assert references == [{"source_PC": high_pc, "type": 23, "target": base, "symbol": name, "addend": 0}]
            lows = [r for r in relas if r["source_PC"] == high_pc + 4 and r["type"] == 24 and r["target"] == high_pc]
            assert len(lows) == 1
            end = base + 2 * count
            assert not any(a["originalVA"] < end and base < a["originalVA"] + a["bytes"] for a in receipt["allocations"].values())
            data = raw[base - 0x8000:end - 0x8000]
            words = list(struct.unpack("<" + "H" * count, data))
            parameters.append(dict(canonical=name, base=base, end_exclusive=end, bytes=len(data),
                                   uint16_count=count, uint16_values_LE=words, source_sha256=sha(data),
                                   source_file_offset=base-0x8000, source_reference=references[0],
                                   own_LOW=lows[0], canonical_true_UND=True, current_allocated_overlap=[],
                                   zero_U16_indices=[i for i, value in enumerate(words) if value == 0],
                                   contains_zero_bytes=0 in data,
                                   absolute_word_occurrences_on_halfword_boundaries=[0x8000+i for i in range(0,len(raw)-3,2) if int.from_bytes(raw[i:i+4],"little")==base]))
        for name, allocation in receipt["allocations"].items():
            if allocation["kind"] == "RAM": continue
            start = allocation["originalVA"] - 0x8000
            sec = witness["byname"][name]
            assert sec["address"] == allocation["originalVA"] and sec["data"] == raw[start:start+allocation["bytes"]]
        if parameter_rows is not None: assert parameter_rows == parameters
        parameter_rows = parameters
        mode_results[mode] = dict(object_sha256=row["integrated_sha256"], numeric_witness_sha256=row["numeric_witness_sha256"],
                                 allocation_sections=641, semantic_RELA_records=len(relas), named_UND=len(addresses),
                                 guard_inventory_relocation_types=[16,17,18,19,44,45,35],
                                 known_control_or_relative_ADD_refs_in_consumer=guard_refs,
                                 known_guard_bypass=[], state_HI_references=state_his,
                                 arbitrary_indirect_entry_or_RAM_alias_closed=False)
    mutants = [
        ("counter_width_LHU_to_LW",0xEE40,4,7<<12), ("limit_width_LHU_to_LW",0xEE48,4,7<<12),
        ("guard_unsigned_to_signed",0xEE54,4,2<<12), ("guard_inverted",0xEE54,4,1<<12),
        ("pointer_offset4_to0",0xEE7E,2,1<<6), ("stride2_to4",0xEE80,2,3<<2),
        ("source_LHU_to_LBU",0xEE86,4,1<<12), ("setter17_to18",0xEFBC,2,3<<2),
        ("setter53_to52",0xF008,4,1<<20), ("canonical_pointer_low_changed",0xEFB0,4,1<<21),
        ("opaque_size12_to13",0xF0B8,2,1<<2)]
    rejected = []
    for name, pc, width, mask in mutants:
        changed = bytearray(raw)
        value = int.from_bytes(changed[pc-0x8000:pc-0x8000+width], "little") ^ mask
        changed[pc-0x8000:pc-0x8000+width] = value.to_bytes(width,"little")
        try: raw_predicate(changed)
        except AssertionError: rejected.append(dict(case=name, PC=pc, rejected=True))
        else: raise AssertionError("accepted source-predicate mutation: " + name)
    gaps = [{"start":base+2*count,"end_exclusive":base+2*count+2,"bytes":2,"proposed_for_storage":False} for base,count,_ in SOURCES]
    counterexamples = [{"base":base,"selected_limit":count,"hypothetical_sampled_limit":count+1,
                        "hypothetical_index":count,"unsigned_guard_passes":count<count+1,
                        "read_start":base+2*count,"read_end_exclusive":base+2*count+2,
                        "outside_proposed_conditional_span":True,
                        "physical_or_actual_reachability_proved":False} for base,count,_ in SOURCES]
    important = [0xEE3C,0xEE40,0xEE44,0xEE48,0xEE4C,0xEE50,0xEE54,0xEE68,0xEE70,0xEE76,0xEE7E,0xEE80,0xEE84,0xEE86,0xEE8A,0xEE8C,0xEE90,0xEE94,
                 0xEFAC,0xEFB0,0xEFB4,0xEFB8,0xEFBC,0xEFC2,0xEFC6,0xEFCA,0xEFCE,0xEFEE,0xEFF2,0xEFF6,0xEFF8,0xEFFC,0xF000,0xF004,0xF008,0xF00C,
                 0xF0B0,0xF0B4,0xF0B8,0xF0BA,0xF0BC,0xF0C0,0xF0C4,0x9192,0x91D0,0x91D4,0x91DA,0x91E0,0x922C]
    return dict(schema="ID2966-three-parameter-source-contract-v1",passed=True,blocking_findings=[],
                receipt=relative(RECEIPT),receipt_sha256=RECEIPT_SHA,firmware_sha256=FW_SHA,
                ELF_reader={"path":relative(READER),"sha256":READER_SHA},snapshots=snapshots,
                parameters=parameter_rows,source_bytes=174,preserved_gaps=gaps,modes=mode_results,
                raw_instruction_evidence=[instruction_map[pc] for pc in important],
                consumer={"entry":0xEE30,"index_address":0x2000BF84,"limit_address":0x2000BF86,
                          "pointer_address":0x2000BF88,"index_and_limit_width":2,"index_unsigned":True,
                          "pointer_loaded_after_guard":True,"data_read_PC":0xEE86,"data_read_width":2,
                          "data_controls_a2_of_call":0xEE94,"callee":0x9124,"callback_value_a0":0xEE30,
                          "a1":0,"a3":0,"nonzero_conversion":"uint32(current_s3 * 1000) / 625",
                          "s3_set_from_entry_a2_PC":0x9192,
                          "entry_a2_equals_conversion_input_condition":"s3 survives optional indirect callback at91B4 and normal represented flow",
                          "selected_resident_slot_for_a1_zero":0x40058,
                          "resident_timer_ABI_or_units_proved":False,"NUL_scan_or_source_copy_observed":False},
                opaque_state_escape={"entry":0xF0B0,"transfer_PC":0xF0C4,"nominal_slot":0x40048,
                                     "a0":0x2000BF84,"a1":0,"a2":12,
                                     "memset_semantics_proved":False,"state_lifetime_or_alias_freedom_proved":False},
                proposal={"representation_permitted":True,"private_const_uint16_arrays":True,"counts":[17,17,53],
                          "separate_real_RO_sections":True,"allocation_alignment_one_permitted":True,
                          "required_little_endian_byte_identity":True,"fixed_original_source_VA_or_explicit_source_map_required":True,
                          "canonical_names_must_remain_UND":True,"canonical_alias_or_auto_binding_permitted":False,
                          "closes_original_C_object_or_lifetime_domain":False,
                          "covers_read_under_conditions":["sampled pointer equals selected original base",
                                                          "sampled limit belongs to same selection (17/17/53)",
                                                          "represented local guard/data path and valid memory accesses",
                                                          "no relevant asynchronous alias or register-context corruption"],
                          "gaps_must_not_be_filled":True,"original_C_declared_extent_proved":False},
                negative_cases=rejected,conditional_extent_counterexamples=counterexamples,
                limits={"all_runtime_aliases_or_indirect_entries_closed":False,"physical_execution":False,
                        "native_generated":False,"D_modified":False,"target_emulated":False,
                        "network":False,"candidate_resident_used_as_original":False})


def main():
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write",action="store_true");group.add_argument("--check",action="store_true")
    args=parser.parse_args();report=derive();data=encoded(report)
    if args.write:
        assert not (HERE/"final-audit.json").exists()
        with (HERE/"report.json").open("xb") as f:f.write(data)
    else:
        assert (HERE/"report.json").read_bytes()==data,"byte-exact replay"
        if (HERE/"final-audit.json").exists():
            seal=read_json(HERE/"final-audit.json")
            assert seal["passed"] and seal["sealed"] and seal["review_sha256"]==sha(data)
            for row in seal["members"]:
                assert Path(row["path"]).name==row["path"]
                b=(HERE/row["path"]).read_bytes()
                assert len(b)==row["bytes"] and sha(b)==row["sha256"]
    print(json.dumps({"passed":True,"mode":"write" if args.write else "check","source_bytes":174,
                      "parameter_counts":[17,17,53],"canonical_names_remain_UND":True,
                      "negative_cases":len(report["negative_cases"]),"current_allocations":641},indent=2))


if __name__=="__main__":main()
