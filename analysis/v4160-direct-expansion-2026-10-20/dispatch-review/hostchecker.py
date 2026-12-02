"""Static raw-field/range certificate. No CPU stepper or firmware execution."""
from pathlib import Path
import hashlib
import json
import struct

START, END = 0x8520, 0x85C8
EXPECTED = "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"


class ProofError(ValueError):
    pass


def need(value, explanation):
    if not value:
        raise ProofError(explanation)


def sx(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def prove_local(blob):
    """Decode operands and establish algebraic constraints, never step a CPU."""
    need(len(blob) == END - START, "168-byte local span required")
    checked = []

    def h(pc):
        return struct.unpack_from("<H", blob, pc - START)[0]

    def w(pc):
        return struct.unpack_from("<I", blob, pc - START)[0]

    def raw(pc, size):
        return blob[pc - START:pc - START + size].hex()

    def field32(pc, opcode, **expected):
        value = w(pc)
        fields = {"opcode": value & 127, "rd": value >> 7 & 31,
                  "funct3": value >> 12 & 7, "rs1": value >> 15 & 31,
                  "rs2": value >> 20 & 31, "funct7": value >> 25}
        need(fields["opcode"] == opcode, f"{pc:X}: wrong opcode")
        for key, val in expected.items():
            need(fields[key] == val, f"{pc:X}: wrong {key}")
        checked.append({"PC": pc, "bytes": raw(pc, 4), "fields": fields})
        return value

    def ci(pc, funct3, rd, immediate=None):
        value = h(pc)
        need(value & 3 == 1 and value >> 13 == funct3,
             f"{pc:X}: wrong compressed immediate class")
        need(value >> 7 & 31 == rd, f"{pc:X}: wrong compressed rd")
        imm = sx((value >> 12 & 1) << 5 | (value >> 2 & 31), 6)
        if immediate is not None:
            need(imm == immediate, f"{pc:X}: wrong compressed immediate")
        checked.append({"PC": pc, "bytes": raw(pc, 2), "rd": rd,
                        "signed_immediate": imm})
        return imm

    def cr(pc, add, rd, rs2):
        value = h(pc)
        need(value & 0xF003 == (0x9002 if add else 0x8002),
             f"{pc:X}: wrong C.ADD/C.MV class")
        need(value >> 7 & 31 == rd and value >> 2 & 31 == rs2,
             f"{pc:X}: wrong C.ADD/C.MV registers")
        checked.append({"PC": pc, "bytes": raw(pc, 2), "rd": rd,
                        "rs2": rs2, "kind": "c.add" if add else "c.mv"})

    def cslli(pc, rd, amount):
        value = h(pc)
        need(value & 3 == 2 and value >> 13 == 0,
             f"{pc:X}: wrong C.SLLI")
        need(value >> 7 & 31 == rd, f"{pc:X}: wrong shift destination")
        shift = (value >> 12 & 1) << 5 | (value >> 2 & 31)
        need(shift == amount, f"{pc:X}: wrong shift amount")
        checked.append({"PC": pc, "bytes": raw(pc, 2), "rd": rd,
                        "shift": shift})

    def branch(pc):
        value = w(pc)
        need(value & 127 == 0x63, f"{pc:X}: expected B-type branch")
        displacement = ((value >> 31) << 12 | (value >> 7 & 1) << 11 |
                        (value >> 25 & 63) << 5 | (value >> 8 & 15) << 1)
        return {"funct3": value >> 12 & 7, "rs1": value >> 15 & 31,
                "rs2": value >> 20 & 31, "target": pc + sx(displacement, 13)}

    def cbranch(pc):
        value = h(pc)
        need(value & 3 == 1 and value >> 13 in (6, 7),
             f"{pc:X}: expected compressed branch")
        displacement = ((value >> 12 & 1) << 8 | (value >> 10 & 3) << 3 |
                        (value >> 5 & 3) << 6 | (value >> 3 & 3) << 1 |
                        (value >> 2 & 1) << 5)
        return {"kind": "beqz" if value >> 13 == 6 else "bnez",
                "rs1": 8 + (value >> 7 & 7),
                "target": pc + sx(displacement, 9)}

    def cj(pc):
        value = h(pc)
        need(value & 3 == 1 and value >> 13 == 5,
             f"{pc:X}: expected C.J")
        d = ((value >> 12 & 1) << 11 | (value >> 11 & 1) << 4 |
             (value >> 9 & 3) << 8 | (value >> 8 & 1) << 10 |
             (value >> 7 & 1) << 6 | (value >> 6 & 1) << 7 |
             (value >> 3 & 7) << 1 | (value >> 2 & 1) << 5)
        return pc + sx(d, 12)

    def destination(pc, size):
        """Conservative destination classification for this static partition."""
        value = w(pc) if size == 4 else h(pc)
        if size == 4:
            op = value & 127
            if op in (0x13, 0x33, 0x17, 0x37, 0x03, 0x67, 0x6F):
                return value >> 7 & 31
            need(op in (0x23, 0x63), f"{pc:X}: unhandled opcode")
            return None
        quad, f3 = value & 3, value >> 13
        if quad == 0:
            if f3 == 2:
                return 8 + (value >> 2 & 7)
            need(f3 == 6, f"{pc:X}: unhandled quadrant0 instruction")
            return None
        if quad == 1:
            if f3 in (0, 2):
                return value >> 7 & 31
            if f3 == 4:
                return 8 + (value >> 7 & 7)
            need(f3 in (5, 6, 7), f"{pc:X}: unhandled quadrant1 instruction")
            return None
        need(quad == 2, f"{pc:X}: invalid instruction width")
        if f3 == 0:
            return value >> 7 & 31
        need(f3 == 4, f"{pc:X}: unhandled quadrant2 instruction")
        if value >> 2 & 31:
            return value >> 7 & 31
        return 1 if value >> 12 & 1 else None

    # 15 independent 32-bit SB operations plus actual C.JR ra, not a raw hole.
    stores = []
    for pc in range(0x855A, 0x8596, 4):
        value = field32(pc, 0x23, funct3=0, rs1=14, rs2=11)
        offset = sx((value >> 25) << 5 | (value >> 7 & 31), 12)
        stores.append({"PC": pc, "offset": offset, "bytes": raw(pc, 4)})
    need([s["offset"] for s in stores] == list(range(14, -1, -1)),
         "table must be exactly descending byte offsets14..0")
    need(h(0x8596) == 0x8082, "table must return through ra")
    table_boundaries = {s["PC"] for s in stores} | {0x8596}
    limit = ci(0x8520, 2, 6)
    need(limit == len(stores) and limit > 0,
         "t1 must equal actual byte-store count")
    cr(0x8522, False, 14, 10)  # a4 = original a0

    # All direct incoming paths to854A: two unsigned guards or a preserved mask.
    guards = []
    for pc in (0x8524, 0x85C2):
        b = branch(pc)
        need(b == {"funct3": 7, "rs1": 6, "rs2": 12, "target": 0x854A},
             f"{pc:X}: must be unsigned t1>=a2 to854A")
        guards.append({"PC": pc, "constraint": f"u32(a2)<={limit}", **b})
    value = h(0x8534)
    need(value & 3 == 1 and value >> 13 == 4 and value >> 10 & 3 == 2,
         "8534 must be C.ANDI")
    need(8 + (value >> 7 & 7) == 12, "8534 must mask a2")
    mask = sx((value >> 12 & 1) << 5 | (value >> 2 & 31), 6)
    need(0 <= mask <= limit, "mask result must fit t1 domain")
    need(cbranch(0x8546) == {"kind": "bnez", "rs1": 12, "target": 0x854A},
         "8546 must branch on masked a2")
    need(h(0x8548) == 0x8082, "8548 fallthrough must return")
    need(branch(0x8542) == {"funct3": 6, "rs1": 14, "rs2": 13, "target": 0x8538},
         "bulk loop must branch back to8538")
    need(cj(0x85A8) == 0x8530 and cj(0x85C6) == 0x852E,
         "direct loop/reentry edges must retain masked/guarded paths")

    # First dispatch's exact dependencies and immediate, with arithmetic derived.
    field32(0x854A, 0x33, rd=13, funct3=0, rs1=6, rs2=12, funct7=0x20)
    cslli(0x854E, 13, 2)
    v = field32(0x8550, 0x17, rd=5)
    first_anchor = (0x8550 + (v & 0xFFFFF000)) & 0xFFFFFFFF
    cr(0x8554, True, 13, 5)
    v = field32(0x8556, 0x67, rd=0, funct3=0, rs1=13)
    first_imm = sx(v >> 20, 12)

    # Second dispatch only comes from a nonzero low-nibble destination residue.
    v = field32(0x8528, 0x13, rd=15, funct3=7, rs1=14)
    mask2 = sx(v >> 20, 12)
    need(mask2 == limit, "destination mask must equal the table domain")
    need(cbranch(0x852C) == {"kind": "bnez", "rs1": 15, "target": 0x85AA},
         "second dispatch must be guarded by nonzero a5")
    v = field32(0x85AA, 0x13, rd=13, funct3=1, rs1=15)
    need(v >> 20 == 2, "second dispatch shift must be exactly2")
    v = field32(0x85AE, 0x17, rd=5)
    second_anchor = (0x85AE + (v & 0xFFFFF000)) & 0xFFFFFFFF
    cr(0x85B2, True, 13, 5)
    cr(0x85B4, False, 5, 1)  # t0 saves prior ra after address arithmetic
    v = field32(0x85B6, 0x67, rd=1, funct3=0, rs1=13)
    second_imm = sx(v >> 20, 12)
    cr(0x85BA, False, 1, 5)  # ra restored after table RET to85BA
    ci(0x85BC, 0, 15, -16)
    sub = h(0x85BE)
    need(sub & 3 == 1 and sub >> 13 == 4 and sub >> 10 & 3 == 3 and
         sub >> 12 & 1 == 0 and sub >> 5 & 3 == 0 and
         8 + (sub >> 7 & 7) == 14 and 8 + (sub >> 2 & 7) == 15,
         "85BE must be C.SUB a4,a5")
    cr(0x85C0, True, 12, 15)

    partition = []
    pc = START
    while pc < END:
        n = 4 if h(pc) & 3 == 3 else 2
        partition.append({"PC": pc, "size": n, "bytes": raw(pc, n),
                          "destination_register": destination(pc, n)})
        pc += n
    need(pc == END, "instruction partition must end exactly")
    need([r["PC"] for r in partition if r["destination_register"] == 6] == [0x8520],
         "t1 must have no other register definitions")
    need(not [r for r in partition if 0x8534 < r["PC"] <= 0x8546 and
              r["destination_register"] in (6, 12)],
         "bulk loop must preserve masked a2 and t1")
    need(not [r for r in partition if 0x855A <= r["PC"] < 0x8598 and
              r["destination_register"] is not None],
         "table must preserve registers including ra,t0,t1,a1,a4,a5")

    # These are arithmetic mappings of proven register domains, not CPU execution.
    def target(kind, index):
        need(type(index) is int, "index must be an integer, not bool/float")
        if kind == "first":
            need(0 <= index <= limit, "first dispatch index out of proved domain")
            address = (first_anchor + ((limit - index) << 2) + first_imm) & 0xFFFFFFFF
            address &= ~1
        elif kind == "second":
            need(1 <= index <= limit, "second dispatch index out of proved domain")
            address = (second_anchor + (index << 2) + second_imm) & 0xFFFFFFFF
            address &= ~1
        else:
            raise ProofError("unknown dispatch kind")
        need(address in table_boundaries, "computed target is not a decoded boundary")
        if kind == "second":
            need(address != 0x8596, "second dispatch must execute at least one store")
        return address

    first = [{"index": n, "target": target("first", n)} for n in range(limit + 1)]
    second = [{"index": n, "target": target("second", n)} for n in range(1, limit + 1)]
    need({x["target"] for x in first} == table_boundaries,
         "first dispatch must cover every SB start and RET")
    need({x["target"] for x in second} == table_boundaries - {0x8596},
         "second dispatch must cover exactly SB starts")
    # Exhaustive direct-edge inventory of the raw partition checks that no
    # unguarded local predecessor was omitted from the three-path argument.
    direct_edges = []
    for row in partition:
        pc, size = row["PC"], row["size"]
        next_pc = pc + size
        value = w(pc) if size == 4 else h(pc)
        successors = []
        if size == 4 and value & 127 == 0x63:
            successors = [next_pc, branch(pc)["target"]]
        elif size == 2 and value & 3 == 1 and value >> 13 in (6, 7):
            successors = [next_pc, cbranch(pc)["target"]]
        elif size == 2 and value & 3 == 1 and value >> 13 == 5:
            successors = [cj(pc)]
        elif size == 4 and value & 127 == 0x67:
            need(pc in (0x8556, 0x85B6), "unexpected indirect control site")
        elif size == 2 and value & 0xF07F == 0x8002:
            need(value >> 7 & 31 == 1, "unexpected dynamic return register")
        else:
            successors = [next_pc]
        for dest in successors:
            direct_edges.append({"source": pc, "target": dest})
    need({e["source"] for e in direct_edges if e["target"] == 0x854A}
         == {0x8524, 0x8546, 0x85C2}, "unexpected incoming path to first dispatch")
    need({e["source"] for e in direct_edges if e["target"] == 0x85AA}
         == {0x852C}, "unexpected incoming path to second dispatch")
    need({e["source"] for e in direct_edges if e["target"] == 0x8538}
         == {0x8536, 0x8542}, "unexpected entry into mask-preserving bulk loop")
    all_boundaries = {r["PC"] for r in partition}
    need(all(e["target"] in all_boundaries for e in direct_edges),
         "direct local target is not an instruction boundary")
    rejected = []
    for kind, indexes in (("first", (-1, limit + 1, 0xFFFFFFFF, True)),
                          ("second", (-1, 0, limit + 1, 0xFFFFFFFF, True))):
        for index in indexes:
            try:
                target(kind, index)
            except ProofError as e:
                rejected.append({"kind": kind, "index": index, "reason": str(e)})
            else:
                raise ProofError("out-of-domain negative fixture was accepted")
    return {"span_start": START, "span_end_exclusive": END,
            "span_sha256": hashlib.sha256(blob).hexdigest(),
            "table_start": 0x855A, "table_end_exclusive": 0x8598,
            "table_bytes": 62, "table_hex": blob[0x855A-START:0x8598-START].hex(),
            "table_sha256": hashlib.sha256(blob[0x855A-START:0x8598-START]).hexdigest(),
            "table_stores": stores, "checked_raw_fields": checked,
            "partition": partition, "first_incoming_unsigned_guards": guards,
            "exhaustive_direct_CFG_edges": direct_edges,
            "third_incoming_mask": {"PC": 0x8534, "register": 12, "mask": mask},
            "first_dispatch": {"anchor": first_anchor, "signed_imm": first_imm,
                               "domain": [0, limit], "finite_targets": first},
            "second_dispatch": {"anchor": second_anchor, "signed_imm": second_imm,
                                "domain": [1, limit], "link_RA": 0x85BA,
                                "finite_targets": second},
            "out_of_domain_fixtures_rejected": rejected}


def audit(firmware):
    image = Path(firmware).read_bytes()
    need(hashlib.sha256(image).hexdigest() == EXPECTED, "wrong original firmware")
    blob = image[START-0x8000:END-0x8000]
    result = prove_local(blob)
    # Mutations enter the same field/range proof, bypassing only source SHA pin.
    # Thus these are substantive proof failures, not merely SHA mismatches.
    fixtures = []
    mutations = (("signed_instead_of_unsigned_entry_guard", 0x8524, 0x2000),
                 ("tail_mask31_instead_of15", 0x8534, 0x40),
                 ("JALR_immediate_minus86_middle_of_SB", 0x85B6, 0x200000),
                 ("table_RET_t0_instead_of_ra", 0x8596, 0x200),
                 ("t1_constant14_instead_of15", 0x8520, 0x4))
    for name, pc, bits in mutations:
        changed = bytearray(blob)
        size = 4 if int.from_bytes(changed[pc-START:pc-START+2], "little") & 3 == 3 else 2
        value = int.from_bytes(changed[pc-START:pc-START+size], "little") ^ bits
        changed[pc-START:pc-START+size] = value.to_bytes(size, "little")
        try:
            prove_local(bytes(changed))
        except ProofError as e:
            fixtures.append({"name": name, "PC": pc, "rejected": True,
                             "reason": str(e)})
        else:
            raise ProofError(f"raw mutation unexpectedly accepted: {name}")
    result["raw_mutation_fixtures"] = fixtures
    result["firmware_sha256"] = EXPECTED
    result["static_only_not_CPU_emulation"] = True
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("firmware", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit(args.firmware)
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    print(json.dumps({"passed": True, "table_bytes": result["table_bytes"],
                      "first_targets": len(result["first_dispatch"]["finite_targets"]),
                      "second_targets": len(result["second_dispatch"]["finite_targets"]),
                      "index_rejections": len(result["out_of_domain_fixtures_rejected"]),
                      "raw_mutation_rejections": len(result["raw_mutation_fixtures"])}))
