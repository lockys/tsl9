"""Bounded raw-operand/index provenance checks; never steps a target CPU."""
from pathlib import Path
import hashlib
import json
import struct

SHA = "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
BASE, GP, TARGET, TABLE = 0x8000, 0x20004000, 0x20004172, 0x1AAE8


def sx(v, n):
    return v - (1 << n) if v & (1 << (n - 1)) else v


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def scan(image):
    """Every two-byte-aligned position, including data and half-instruction hits."""
    gp_accesses, origins, pairs = [], [], []
    fp_accesses = []
    for off in range(0, len(image) - 3, 2):
        w = struct.unpack_from("<I", image, off)[0]
        pc, op, f3, rs1 = BASE + off, w & 127, w >> 12 & 7, w >> 15 & 31
        if op in (3, 0x23, 7, 0x27) and rs1 == 3:
            store = op in (0x23, 0x27)
            imm = sx((w >> 25) << 5 | (w >> 7 & 31), 12) if store else sx(w >> 20, 12)
            width = ({0: 1, 1: 2, 2: 4}.get(f3) if store else
                     {0: 1, 1: 2, 2: 4, 4: 1, 5: 2}.get(f3))
            if op in (7, 0x27):
                width = {2: 4, 3: 8}.get(f3)
            address = GP + imm
            if width and address <= TARGET < address + width:
                row = {"PC": pc, "bytes": image[off:off+4].hex(), "opcode": op,
                       "funct3": f3, "signed_offset": imm, "width": width,
                       "address_under_GP_assumption": address,
                       "access": "store" if store else "load",
                       "data_register": w >> 20 & 31 if store else w >> 7 & 31}
                (fp_accesses if op in (7, 0x27) else gp_accesses).append(row)
        if op == 0x13 and f3 == 0 and rs1 == 3:
            imm = sx(w >> 20, 12)
            origins.append({"PC": pc, "bytes": image[off:off+4].hex(),
                            "destination_register": w >> 7 & 31,
                            "GP_offset": imm, "address": GP + imm})
        if op not in (0x17, 0x37) or off + 8 > len(image):
            continue
        rd = w >> 7 & 31
        b = struct.unpack_from("<I", image, off + 4)[0]
        if rd == 0 or b >> 15 & 31 != rd:
            continue
        anchor = ((pc if op == 0x17 else 0) + (w & 0xFFFFF000)) & 0xFFFFFFFF
        op2, f2 = b & 127, b >> 12 & 7
        width = None
        if op2 == 0x23:
            delta = sx((b >> 25) << 5 | (b >> 7 & 31), 12)
            width = {0: 1, 1: 2, 2: 4}.get(f2)
        elif op2 in (3, 0x13):
            delta = sx(b >> 20, 12)
            if op2 == 3:
                width = {0: 1, 1: 2, 2: 4, 4: 1, 5: 2}.get(f2)
            elif f2 != 0:
                continue
        else:
            continue
        address = (anchor + delta) & 0xFFFFFFFF
        if address == TARGET or (width and address <= TARGET < address + width):
            pairs.append({"PC": pc, "next_PC": pc + 4,
                          "bytes": image[off:off+8].hex(), "address": address,
                          "opcode2": op2, "width": width})
    return {"two_aligned_positions_checked": len(range(0, len(image) - 3, 2)),
            "GP_integer_accesses_covering_byte": gp_accesses,
            "GP_FP_shape_candidates_covering_byte": fp_accesses,
            "all_GP_ADDI_origins": origins,
            "adjacent_AUIPC_LUI_memory_ADDI_pairs_covering_exact_byte": pairs,
            "scope_limit": "Raw operand candidates, not proof of code or absence of other writer forms, nonadjacent aliases, loaded pointers, DMA or ROM effects."}


def prove_local(image):
    def word(pc):
        return struct.unpack_from("<I", image, pc - BASE)[0]

    def half(pc):
        return struct.unpack_from("<H", image, pc - BASE)[0]

    def form(pc, opcode, f3=None, rd=None, rs1=None, rs2=None):
        w = word(pc)
        need(w & 127 == opcode, f"{pc:X}: wrong opcode")
        for name, value, actual in (("f3", f3, w >> 12 & 7),
                                     ("rd", rd, w >> 7 & 31),
                                     ("rs1", rs1, w >> 15 & 31),
                                     ("rs2", rs2, w >> 20 & 31)):
            if value is not None:
                need(value == actual, f"{pc:X}: wrong {name}")
        return w

    def auipc_addi(hi, lo, reg):
        a = form(hi, 0x17, rd=reg)
        b = form(lo, 0x13, 0, reg, reg)
        return (hi + (a & 0xFFFFF000) + sx(b >> 20, 12)) & 0xFFFFFFFF

    gp = auipc_addi(0x186AA, 0x186AE, 3)
    need(gp == GP, "reset GP value mismatch")
    a = form(0x186DE, 0x13, 0, 10, 3)
    start = gp + sx(a >> 20, 12)
    end = auipc_addi(0x186E2, 0x186E6, 11)
    need(start == 0x20004080 and end == 0x2000C958, "clear endpoints mismatch")
    form(0x186EE, 0x23, 2, rs1=10, rs2=0)
    need(word(0x186EE) >> 25 == 0 and word(0x186EE) >> 7 & 31 == 0,
         "zero store offset must be0")
    need(half(0x186F2) == 0x0511, "clear pointer increment must be4")
    for pc, f3, rs1, rs2, target in ((0x186EA, 7, 10, 11, 0x186F8),
                                     (0x186F4, 6, 10, 11, 0x186EE)):
        w = form(pc, 0x63, f3, rs1=rs1, rs2=rs2)
        d = ((w >> 31) << 12 | (w >> 7 & 1) << 11 |
             (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1)
        need(pc + sx(d, 13) == target, "clear branch target mismatch")
    need(start <= TARGET < end and start % 4 == end % 4 == 0,
         "index byte must lie in normal reset clear range")
    clearing_word = TARGET & ~3

    load = form(0x17832, 3, 4, 15, 3)
    need(sx(load >> 20, 12) == 370, "index LBU offset mismatch")
    shift = form(0x17836, 0x13, 1, 12, 15)
    need(shift >> 20 == 2, "index scale must be4")
    need(auipc_addi(0x1783A, 0x1783E, 13) == TABLE, "table base mismatch")
    need(half(0x17842) == 0x96B2, "must add scaled index to table base")
    need(half(0x17844) == 0x4294, "must LW word at computed base offset0")
    need(half(0x17856) == 0x0785, "writer must increment same a5 by1")
    need(half(0x17858) == 0x471D, "modulus register must be7")
    rem = form(0x1785A, 0x33, 6, 15, 15, 14)
    need(rem >> 25 == 1, "writer must be signed REM")
    store = form(0x17868, 0x23, 0, rs1=3, rs2=15)
    need(sx((store >> 25) << 5 | (store >> 7 & 31), 12) == 370,
         "writer must store byte to same GP offset")
    # No intervening a5 definition can be silently ignored. These exact raw
    # instructions cover the linear def-use path LBU->table access->REM->SB.
    invariant_words = {0x17846: "4166", 0x17848: "7d16", 0x1784A: "b3f5c600",
                       0x1784E: "718f", 0x17850: "c205", 0x17852: "4d8f",
                       0x17854: "3ac4", 0x1785E: "c182", 0x17860: "2306d100",
                       0x17864: "13060032"}
    for pc, encoded in invariant_words.items():
        need(image[pc-BASE:pc-BASE+len(encoded)//2].hex() == encoded,
             f"{pc:X}: intervening original instruction changed")
    # Pure integer domain arithmetic, not execution of decoded instructions.
    updates = [(i + 1) % 7 for i in range(256)]
    need(min(updates) == 0 and max(updates) == 6,
         "byte-source update range must be0..6")
    closed = all((i + 1) % 7 in range(7) for i in range(7))
    need(closed, "conditional seven-state recurrence must be closed")
    available = BASE + len(image) - TABLE
    need(available == 280, "provided table-base suffix changed")
    return {"reset_GP": gp, "clear_start": start, "clear_end_exclusive": end,
            "zero_store_PC": 0x186EE, "zero_store_covering_word": clearing_word,
            "zero_store_word_iteration_from_start": (clearing_word - start) // 4,
            "normal_completed_reset_value": 0,
            "first_load_PC": 0x17844, "index_source_PC": 0x17832,
            "post_read_update_PC": 0x1785A, "writer_PC": 0x17868,
            "post_writer_byte_domain": [0, 6], "source_byte_domain": [0, 255],
            "u8_domain_required_read_span_bytes": 1024,
            "available_original_suffix_bytes": available,
            "missing_suffix_bytes_for_unrestricted_u8": 1024 - available,
            "last_fully_in_image_index": available // 4 - 1,
            "conditional_initial_zero_plus_only_writer_induction": closed,
            "actual_lifetime_invariant_proved": False,
            "counterexamples_to_using_future_modulo_as_prior_guard": [
                {"first_i": 7, "load_address": TABLE + 28, "would_next_store": 1},
                {"first_i": 70, "load_address": TABLE + 280,
                 "outside_supplied_file": True, "would_next_store": 1},
                {"first_i": 255, "load_address": TABLE + 1020,
                 "outside_supplied_file": True, "would_next_store": 4}],
            "counterexample_limit": "Arithmetic states not proven reachable on actual hardware; demonstrate why a post-read modulus alone is not a prior guard."}


def audit(path):
    image = Path(path).read_bytes()
    need(hashlib.sha256(image).hexdigest() == SHA, "wrong fixed original")
    result = {"source_sha256": SHA, "raw_scan": scan(image),
              "local_numeric_proof": prove_local(image)}
    rejected = []
    for name, pc, bits in (("modulus7_to15", 0x17858, 0x20),
                           ("LBU_to_signed_LB", 0x17832, 0x4000),
                           ("zero_store_to_nonzero_register", 0x186EE, 0x100000)):
        mutant = bytearray(image)
        n = 4 if int.from_bytes(mutant[pc-BASE:pc-BASE+2], "little") & 3 == 3 else 2
        w = int.from_bytes(mutant[pc-BASE:pc-BASE+n], "little") ^ bits
        mutant[pc-BASE:pc-BASE+n] = w.to_bytes(n, "little")
        try:
            prove_local(mutant)  # semantic/raw checks; no hash-only rejection
        except ValueError as e:
            rejected.append({"name": name, "reason": str(e)})
        else:
            raise ValueError("negative mutation was accepted")
    result["raw_mutation_rejections"] = rejected
    result["target_execution"] = False
    result["CPU_stepper_or_emulation"] = False
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("firmware", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit(args.firmware)
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True,
                      "direct_GP_access_count": len(result["raw_scan"]["GP_integer_accesses_covering_byte"]),
                      "mutations_rejected": len(result["raw_mutation_rejections"]),
                      "actual_lifetime_invariant_proved": False}))
