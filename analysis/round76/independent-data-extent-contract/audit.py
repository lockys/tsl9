"""R76 bounded metadata audit. Never opens a firmware, carrier, or ELF payload.

This is an instruction/operand checker and integer-range calculation, not a
firmware interpreter. It reads retained code JSON and prior contract metadata.
The only writable directory is this script's own evidence directory.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUND = HERE.parent
W = ROUND.parent
BASELINE_MANIFEST = Path("C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json")
BASELINE_SHA = "d214a56aed5d75880384996cf83dcf03a6cc57a3a2e0ae7a8cadd7b45d8a554e"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def save(name, value):
    p = HERE / name
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def norm(s):
    return re.sub(r"0x[0-9a-fA-F]+", lambda m: str(int(m[0], 16)), s.lower())


def signed12(v):
    return v - 4096 if v & 2048 else v


def load_inputs():
    sources = {
        "frontier": ROUND / "unresolved-frontier.json",
        "scope": ROUND / "SCOPE.md",
        "code75": W / "seventy-fifth-round/code-final-capture.json",
        "code76": ROUND / "callback-closure-code.json",
        "event60": W / "sixtieth-round/event-handler-code.json",
        "copy54": W / "fifty-fourth-round/native-specs.json",
        "hal58": W / "fifty-eighth-round/hal-init-code-candidate.json",
        "descriptor72": W / "seventy-second-round/independent-descriptor-contract/contract.json",
        "descriptor72_evidence": W / "seventy-second-round/independent-descriptor-contract/evidence.json",
        "descriptor72_seal": W / "seventy-second-round/independent-descriptor-contract/final-audit.json",
        "public_header": W / "hardware/wchble_rom.h",
        "baseline_manifest": BASELINE_MANIFEST,
    }
    docs, guards = {}, []
    for k, p in sources.items():
        b = p.read_bytes()
        guards.append({"key": k, "path": str(p), "bytes": len(b), "sha256": sha(b)})
        docs[k] = json.loads(b) if p.suffix == ".json" else b.decode("latin1" if k=="public_header" else "utf-8-sig")
    assert next(x for x in guards if x["key"] == "baseline_manifest")["sha256"] == BASELINE_SHA
    assert docs["baseline_manifest"]["round"] == 75
    assert len(docs["baseline_manifest"]["files"]) == 421
    assert docs["baseline_manifest"]["source_model_inputs"] == 273
    assert docs["frontier"]["passed"] is True
    assert docs["frontier"]["original_payload_selected"] is False
    # Frontier is a historical producer. The current SCOPE has appended code
    # phases; guard its actual identity without relabelling that old producer.
    assert re.fullmatch(r"[0-9a-f]{64}", docs["frontier"]["scope_sha256"])
    # Bind the public SDK candidate contract to its already sealed member.
    old_seal = docs["descriptor72_seal"]
    for key, member in [("descriptor72","contract.json"),("descriptor72_evidence","evidence.json")]:
        old_member = next(x for x in old_seal["members"] if x["path"]==member)
        assert old_member["sha256"] == next(x for x in guards if x["key"]==key)["sha256"]
    assert next(x for x in guards if x["key"]=="public_header")["sha256"] == "fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e"
    return docs, guards


def row_index(docs):
    rows = {}
    origins = {}

    def add(row, origin):
        r = {k: row[k] for k in ("addr", "size", "opcode", "bytes")}
        a = r["addr"]
        if a in rows:
            assert rows[a]["bytes"].lower() == r["bytes"].lower(), (hex(a), origin)
            assert rows[a]["size"] == r["size"], (hex(a), origin)
            assert norm(rows[a]["opcode"]) == norm(r["opcode"]), (hex(a), origin)
        else:
            rows[a] = r
        origins.setdefault(a, []).append(origin)

    # Frontier is already a bounded code-only canonical selection.
    for s in docs["frontier"]["symbols"]:
        for site in s["sites"]:
            for r in site["canonical_context"]:
                add(r, "frontier:" + s["name"])
    for key in ("code75", "code76"):
        for b in docs[key]["callbacks"]:
            for r in b["rows"]:
                add(r, key + ":" + hex(b["start"]))
    for r in docs["event60"]["rows"]:
        add(r, "event60:0x11844")
    # Select code-only rows, not the R54 table payload/entries.
    body = next(b for b in docs["copy54"]["functions"] if b["start"] == 0x19944)
    for r in body["ops"]:
        add(r, "copy54:0x19944")
    for r in docs["hal58"]["rows"]:
        add(r, "hal58:0x19736")
    return rows, origins


def check_op(rows, pc, expected):
    assert norm(rows[pc]["opcode"]) == norm(expected), (hex(pc), rows[pc]["opcode"], expected)


def decode_pair(rows, site):
    r = rows[site]
    i = int.from_bytes(bytes.fromhex(r["bytes"]), "little")
    assert r["size"] == 4 and i & 0x7f == 0x17
    nxt = rows[site + 4]
    j = int.from_bytes(bytes.fromhex(nxt["bytes"]), "little")
    assert nxt["size"] == 4 and j & 0x7f in (0x13, 0x03, 0x23)
    assert ((i >> 7) & 31) == ((j >> 15) & 31)
    low = (((j >> 25) << 5) | ((j >> 7) & 31)) if j & 0x7f == 0x23 else ((j >> 20) & 0xfff)
    return (site + (i & 0xfffff000) + signed12(low)) & 0xffffffff


def intervals_union(items):
    out = []
    for lo, hi in sorted(items):
        assert lo < hi
        if out and lo <= out[-1][1]:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def build(docs, rows, origins):
    selected = [s for s in docs["frontier"]["symbols"]
                if "data" in s["classification"] or s["name"] == "tsl9_mode_reference_199fc"]
    assert len(selected) == 41
    assert Counter(s["classification"] for s in selected) == {
        "data or untyped address; extent/consumer proof required": 40,
        "application interval address; consumer proof required": 1,
    }
    by_addr = {s["original_targets"][0]: s for s in selected}
    assert len(by_addr) == 41
    records = []
    used = set()

    def add(addr, category, pcs, explanation, offset=None, count=None, condition=None, **extra):
        s = by_addr[addr]
        assert len(s["sites"]) == 1 and len(s["original_targets"]) == 1
        site = s["sites"][0]["site"]
        assert decode_pair(rows, site) == addr, s["name"]
        pcs = sorted(set([site, site + 4] + pcs))
        for pc in pcs:
            assert pc in rows, hex(pc)
            used.add(pc)
        rec = {"name": s["name"], "original_point": addr, "original_point_hex": hex(addr),
               "HI_site": site, "category": category, "evidence_PCs": pcs,
               "explanation": explanation, "condition": condition,
               "object_extent_proved": False, "referenced_contents_read": False,
               "native_or_physical_success_proved": False}
        if offset is not None:
            rec["candidate_window"] = {"start": addr + offset, "end_exclusive": addr + offset + count,
                                       "bytes": count, "offset_from_symbol": offset}
        rec.update(extra)
        records.append(rec)

    # Byte lookup bounds follow actual pre-load narrowing, not adjacent origins.
    small = [
        (0x19b40, 0, 16, [0xca7c,0xca80,0xca84,0xca88,0xca8c,0xca9e,0xcaa0], "(U8+1)&15 before LBU"),
        (0x19b50, 0, 16, [0xc7e2,0xc7e8,0xc7ea,0xc7f8,0xc7fc,0xc820,0xc826,0xc832,0xc834], "masked U8 index0..15; selector6/8 path"),
        (0x19b60, 0, 16, [0xc7e2,0xc7e8,0xc7ea,0xc7f8,0xc802,0xc856,0xc858], "same masked index; selector2/4 path"),
        (0x1a17c, 0, 16, [0x1077c,0x1078a,0x1078c,0x10790,0x10794,0x10796,0x10798], "((U8+16)&255)>>4 gives0..15 before LBU"),
        (0x1a1b0, 0, 15, [0x108b4,0x108b8,0x108ba,0x108bc,0x108d0,0x108d4,0x108de,0x108e0], "positive1..256 REM15 gives0..14 before LBU"),
        (0x1a1c0, 0, 15, [0x108b4,0x108b8,0x108ba,0x108bc,0x108d0,0x108fc,0x10900,0x1090a,0x1090c], "same REM15 index; stateword0 branch"),
        (0x1a1d0, 0, 15, [0x108b4,0x108b8,0x108ba,0x108bc,0x108d0,0x108fc,0x10900,0x10928,0x1092a], "same REM15 index; nonzero stateword branch"),
        (0x1a7d0, 0, 8, [0xf772,0xf77a,0xf786,0xf788], "U8>>5 gives0..7 before LBU"),
        (0x1a7d8, 1, 7, [0xf8a8,0xf8ac,0xf8ae,0xf8b8,0xf8ba], "U8&7 then zero bypass: only offsets1..7 read; offset0 is not justified"),
    ]
    for a, off, size, pcs, why in small:
        add(a, "direct_byte_lookup", pcs, why, off, size,
            "Local admitted path reaches the load; no table content/type inferred.", access_width=1,
            consumer_sites=[pcs[-1]])
    check_op(rows, 0x108bc, "rem a5, a5, a4")
    check_op(rows, 0xc7ea, "andi a5, a5, 15")
    check_op(rows, 0xf8ae, "beqz a4, 0xf8d8")

    # Actual length operands at fresh ROM-slot calls. No ROM implementation proof.
    compares = [
        (0x1a240,4,0x12234,0x1222e,0x12240),
        (0x1a248,7,0x11916,0x11912,0x11922),
        (0x1a250,19,0x1192c,0x11928,0x11938),
        (0x1a264,5,0x11a84,0x11a80,0x11a90),
        (0x1a26c,11,0x11b4e,0x11b4a,0x11b5a),
        (0x1a278,5,0x11bac,0x11ba8,0x11bb8),
        (0x1a280,4,0x11bc0,0x11bbc,0x11bcc),
        (0x1a288,13,0x11bd4,0x11bd0,0x11be0),
        (0x1a298,6,0x11bec,0x11be8,0x11bf8),
        (0x1a2a0,8,0x11d6a,0x11d66,0x11d76),
        (0x1a2ac,6,0x11e5e,0x11e5a,0x11e6a),
        (0x1a2b4,10,0x11f30,0x11f2c,0x11f3c),
        (0x1a2c0,2,0x11f9a,0x11f96,0x11fa6),
        (0x1a2c4,9,0x11fae,0x11faa,0x11fba),
    ]
    for a, size, length_pc, load_pc, call_pc in compares:
        check_op(rows, length_pc, "li a2, " + str(size))
        assert re.fullmatch(r"lw a5, (0|60)\(s6\)", rows[load_pc]["opcode"])
        check_op(rows, call_pc, "jalr a5")
        base_pcs=[0x118c8,0x118e4] if "0(s6)" in rows[load_pc]["opcode"] else [0x11be4]
        add(a, "ROM_compare_operand", [length_pc,load_pc,call_pc]+base_pcs,
            "Fresh ROM+60 slot with fixed a2; reference compare operand, not a string/key type or proven readable object.",
            0, size, "0x4003C must implement the expected bounded comparison ABI; no physical ROM callability proved.",
            ROM_slot=0x4003c, length_operand=size, call_site=call_pc)

    check_op(rows, 0x19748, "lw a5, 60(s0)")
    check_op(rows, 0x1974e, "li a2, 21")
    add(0x1a7a0, "ROM_compare_operand", [0x19744,0x19748,0x1974a,0x1974e,0x19758,0x1975a,0x1975c],
        "Version compatibility comparison operand; failure path retains self-loop. No version bytes inspected.",
        0, 21, "Same unproved ROM comparison ABI; content/compatibility outcome remains unknown.",
        ROM_slot=0x4003c, length_operand=21, call_site=0x19758)
    for a, count, pcs, site in [
        (0x19d70,3,[0xd11e,0xd120,0xd124,0xd12e],0xd12e),
        (0x1a334,4,[0x12fc0,0x12fc2,0x12fcc,0x12fce],0x12fce),
    ]:
        add(a, "ROM_copy_operand", pcs, "Fixed a2 source operand at freshly loaded ROM+76 call.",
            0, count, "0x4004C copy ABI and successful memory effects remain external obligations.",
            ROM_slot=0x4004c, length_operand=count, call_site=site)
    check_op(rows, 0xd124, "li a2, 3")
    check_op(rows, 0x12fc2, "li a2, 4")

    check_op(rows, 0x1297a, "li a2, 110")
    check_op(rows, 0x12988, "jal ra, 0x19944")
    add(0x199fc, "retained_code_copy_source", [0x1297a,0x12986,0x12988,0x1298c,0x12992,
        0x1994a,0x19958,0x1995c,0x19968,0x19994,0x199bc,0x199d0,0x199f0,0x199f4],
        "a1 is source, a2=110, a0=sp+16; existing19944 uses byte/word paths. This is not a constant payload generator.",
        0, 110, "Copy path executes with non-wrapping destination end; alignment/wrap/overlap contracts are preserved, not silently fixed.",
        length_operand=110, callee=0x19944, destination="sp+16")

    # Three installed scheduling-operand tables: U16 width from retained R76 ECEA.
    common = [0xee6e,0xee72,0xee76,0xee7c,0xee80,0xee84,0xee88,0xee94,0xee96,0xee9a,0xeea4,
              0xecf6,0xecfa,0xecfe,0xed02,0xed06,0xed0a,0xed0e,0xed38,0xed3a,0xed3e,0xed40,0xed4e]
    check_op(rows, 0xed0e, "bltu a5, a4, 0xed38")
    check_op(rows, 0xed3a, "slli a5, a5, 0x1")
    check_op(rows, 0xed40, "lhu a2, 0(a5)")
    table_bindings = {
        "index_u16": decode_pair(rows, 0xed06),
        "length_u16": decode_pair(rows, 0xecfe),
        "pointer_slot": decode_pair(rows, 0xee6e),
    }
    assert decode_pair(rows, 0xecf6) == table_bindings["index_u16"]
    assert decode_pair(rows, 0xee7c) == table_bindings["length_u16"]
    assert decode_pair(rows, 0xee84) == table_bindings["index_u16"]
    assert table_bindings["pointer_slot"] == table_bindings["index_u16"] + 4
    assert table_bindings["length_u16"] == table_bindings["index_u16"] + 2
    assert decode_pair(rows, 0xeeba) == table_bindings["pointer_slot"]
    for a, count, extra in [(0x1a0c8,17,[]),(0x1a0ec,17,[0xeeb0]),(0x1a110,53,[0xeeba,0xeebe,0xeec2,0xeec6])]:
        add(a, "installed_U16_table", common+extra,
            "Producer stores pointer/count and zero index before scheduling ECEA. Consumer reads U16 index/count, guards index<count, then loads U16 at pointer+2*index.",
            0, count*2, "Completed matching producer installation and stable pointer/count pair until callback are required; concurrent/interfering writes and atomicity are not proved.",
            element_count=count, access_width=2, RAM_bindings=table_bindings,
            consumer_sites=[0xed40], guard_site=0xed0e,
            installation_order=[{"site":0xee72 if a!=0x1a110 else 0xeebe,"effect":"pointer SW"},
                                {"site":0xee80,"effect":"count SH"},{"site":0xee88,"effect":"index SH0"},
                                {"site":0xeea4,"effect":"scheduler tail after stores"}],
            scheduler_args={"callback":0xecea,"a1":0,"a2":20,"a3":0})
    check_op(rows, 0xee76, "li a5, 17")
    check_op(rows, 0xeec2, "li a5, 53")

    # These are finite RAW load overapproximations, not proofs of a small table object.
    deferred = [
        (0x19b70, [0xc966,0xc96a,0xc96e,0xc970,0xc972,0xc978,0xc97c,0xc980,0xc984,0xc986,0xc988,0xc98c,0xc98e,0xc990,0xc99a,0xc99c,0xc99e],
         0,416,"row=0/10+(byte5&15), column=(byte4+1)&15: raw row0..25, not inferred20 rows.",
         "A smaller320B window would need byte5 low nibble<=9; no such local guard is present.",320),
        (0x19cb0,[0xc966,0xc96e,0xc970,0xc972,0xc978,0xc97c,0xc980,0xcaaa,0xcaac,0xcaae,0xcab0,0xcab2,0xcab4,0xcabe,0xc99a,0xc99c,0xc99e],
         16,96,"row=(rawbyte4>>6)+(middle bits nonzero?3:0) gives1..6 on nonzero top-bit branch; columns0..15.",
         "Actual raw reads are offsets16..111. A96B prefix starting at base is not the same interval.",None),
        (0x19d10,[0xcd44,0xcd48,0xcd4c,0xcd54,0xcd64,0xcd68,0xcd7e,0xcd94,0xcd98,0xcd9c,0xcd9e,0xcda2,0xcdb4,0xcdb6,0xcdb8,0xcdc6,0xcdca,0xcdce,0xcdd6,0xcdd8,0xcdda,0xcdde,0xcde4,0xcde6],
         0,4096,"Reloaded U8 row is shifted raw by4. Descriptor stores use row&7, but that does not mask the address row.",
         "A96B six-row table requires an independently established row<=5 invariant; neither REM3 on a different value nor descriptor masking proves it.",96),
        (0x1a18c,[0x104c6,0x104ca,0x104cc,0x104da,0x104ea,0x104ec,0x104f4,0x104f8,0x104fa,0x10502,0x10504,0x1050e],
         0,274,"row17*(predicate!=0); first byte at row, then byte at row+U8_counter+1. AND15 happens after the read.",
         "A34B two-row table requires GP328<=15 at entry; later counter normalization cannot prove the first read.",34),
        (0x1a7c8,[0xa058,0xa05c,0xa062,0xa066,0xa068,0xa06c,0xa070,0xa07c,0xa07e],
         0,512,"GP184 is freshly loaded U8 then multiplied by2 before LHU.",
         "A smaller table needs a pre-read state invariant; this bounded consumer analysis does not establish any relation between the preceding return value and this freshly loaded counter.",None),
        (0x1a76c,[0x17606,0x1760a,0x17616,0x17618,0x1761a,0x1761c,0x1761e,0x17624,0x1762a,0x1762c,0x1762e,0x17632,0x1763c],
         0,1024,"GP370 U8 index is multiplied by4 and LW is consumed as scalar bitfields. REM7 and SB occur after LW.",
         "A28B seven-word lookup needs GP370<=6 at entry; post-read REM7 is insufficient. Word is not proved to be a function pointer.",28),
        (0x1a2d0,[0x11eb0,0x11eb4,0x11eb8,0x11ec0,0x11ec6,0x11ec8,0x11ecc,0x11ed0,0x11ed2,0x11ed4,0x11ed8,0x11ede,0x11ee0,0x11ee2,0x11ee8,0x11eee,0x11ef0,0x11ef4,0x11ef8,0x11f12,0x11f1e,0x11f22,0x11f24,0x11f26],
         0,1572,"Loop4 positions; operand address=base+6*(2*position+U8_state), compare operand a2=6. State normalization follows comparison.",
         "A48B eight-pattern window requires all four GP332..335 state bytes<=1 before each comparison and a stable external comparison ABI.",48),
    ]
    for a, pcs, off, count, why, condition, proposed in deferred:
        add(a, "raw_bound_without_small_object_proof", pcs, why, condition=condition,
            raw_potential_access={"start":a+off,"end_exclusive":a+off+count,"bytes":count,"offset_from_symbol":off},
            smaller_conditional_prefix_bytes=proposed,
            admitted_window=False)

    descriptor = docs["descriptor72"]["descriptor"]
    gap = docs["descriptor72"]["other_public_candidate"]
    assert descriptor["original_extent_proved"] is False and descriptor["a2_is_not_descriptor_length"] is True
    assert gap["original_data_extent_or_pointer_ABI_proved"] is False
    add(0x19a94,"ABI_extent_unproved",[0x8f90,0x8f94,0x8f9c,0x8f9e,0x8fa0,0x8fa4],
        "Observed a0=gp,a1=4,a2=16,a3=19A94 at slot40130. Retained public SDK candidate names a2 encKeySize, not descriptor length.",
        condition="Need actual ROM/version-matched descriptor ABI and layout/valid pointer evidence; public12B candidate alone is not original proof.",
        ROM_slot=0x40130, public_candidate_bytes=12, public_candidate_not_original_proof=True)
    add(0x19a78,"ABI_extent_unproved",[0x8a22,0x8a26,0x8a2a,0x8a32,0x8a34],
        "a2 address operand passed to slot401A4; public three-callback candidate does not prove original descriptor extent.",
        condition="Need matching ROM callback ABI/extent; a0 retention and pointer contents remain unproved.", ROM_slot=0x401a4)
    for a in (0x1a300,0x1a30c):
        add(a,"ABI_extent_unproved",[0x121ec,0x121f0,0x121f4,0x121fc,0x12204],
            "Two distinct address operands passed together as a1/a2 to slot401B0; no length operand.",
            condition="Need slot401B0 consumer ABI/field loads. The12-byte distance between origins does not establish either extent.", ROM_slot=0x401b0)

    records.sort(key=lambda x:x["name"])
    abi_models={
        0x4003c:{"API":"tmos_memcmp","return":"BOOL; TRUE=same, FALSE=different; not libc memcmp tri-state","length_argument":"a2 uint32_t bytes","header_line":2773},
        0x4004c:{"API":"tmos_memcpy","return":"void","length_argument":"a2 uint32_t bytes","header_line":2777},
        0x40130:{"API":"GATTServApp_RegisterService","return":"bStatus_t","pointer_arguments":"a0 pAttrs; a3 pServiceCBs","a2_role":"uint8 encKeySize, not extent","header_lines":[3990,3991]},
        0x401a4:{"API":"GAPRole_PeripheralStartDevice","return":"bStatus_t","pointer_arguments":"a1 gapBondCBs_t*, a2 gapRolesCBs_t*","header_line":4619},
        0x401b0:{"API":"GAPRole_CentralStartDevice","return":"bStatus_t","pointer_arguments":"a1 gapBondCBs_t*, a2 gapCentralRoleCB_t*","header_line":4659},
    }
    for rec in records:
        if rec.get("ROM_slot") in abi_models:
            rec["documented_ABI_model"]=dict(abi_models[rec["ROM_slot"]],
                model_only=True,original_ROM_version_or_callability_proved=False)
    # The extra base byte is a separately declared retention choice, not an
    # observed load, zero fill, or inferred original array field.
    for rec in records:
        if "candidate_window" not in rec:
            continue
        rec["observed_or_requested_window"]=dict(rec["candidate_window"])
        rec["selected_window_proposal"]=dict(rec["candidate_window"])
        rec["numeric_origin_prefix_bytes"]=0
        if rec["original_point"]==0x1a7d8:
            rec["selected_window_proposal"]={"start":0x1a7d8,"end_exclusive":0x1a7e0,"bytes":8,"offset_from_symbol":0}
            rec["numeric_origin_prefix_bytes"]=1
            rec["prefix_condition"]="Parent must separately admit and retain the actual original base byte0; it is unobserved by this lookup, never a fabricated zero or a semantic8-element proof."
        rec["selected_overlaps"]=[]
    proposals=[r for r in records if "selected_window_proposal" in r]
    for a in proposals:
        aw=a["selected_window_proposal"]
        for b in proposals:
            bw=b["selected_window_proposal"]
            if a is not b and max(aw["start"],bw["start"])<min(aw["end_exclusive"],bw["end_exclusive"]):
                a["selected_overlaps"].append(b["name"])
    assert {x["name"] for x in records} == {x["name"] for x in selected}
    counts = Counter(x["category"] for x in records)
    assert counts == {"direct_byte_lookup":9,"ROM_compare_operand":15,"ROM_copy_operand":2,
                      "retained_code_copy_source":1,"installed_U16_table":3,
                      "raw_bound_without_small_object_proof":7,"ABI_extent_unproved":4}, counts
    windows = [x["candidate_window"] for x in records if "candidate_window" in x]
    union = intervals_union((x["start"],x["end_exclusive"]) for x in windows)
    assert len(windows) == 30 and sum(y-x for x,y in union) == 545
    selected_union=intervals_union((r["selected_window_proposal"]["start"],r["selected_window_proposal"]["end_exclusive"]) for r in proposals)
    assert sum(y-x for x,y in selected_union)==546
    return records, counts, union, used


def finite_countercases(records):
    by_addr={r["original_point"]:r for r in records}
    tests=[]
    def test(name, condition, detail):
        assert condition, name
        tests.append({"name":name,"passed":True,"evidence":detail})
    # Pure arithmetic of operand domains. No target state, memory or instruction execution.
    test("REM15_after_U8_plus1", {(x+1)%15 for x in range(256)} == set(range(15)), "positive signed REM domain0..14")
    test("byte_shift5", {x>>5 for x in range(256)} == set(range(8)), "LBU domain0..255 before SRLI5")
    test("nonzero_low3", {x&7 for x in range(256) if x&7} == set(range(1,8)), "zero branch bypasses data offset0")
    test("descriptor16_is_not_bytes", "candidate_window" not in by_addr[0x19a94], "SDK encKeySize candidate; no16B extent")
    test("neighbor_distance_not_descriptor_extent", "candidate_window" not in by_addr[0x1a300], "1A30C-1A300=12 is not a consumer length")
    test("19B70_low_nibble15_countercase", (10+15)*16+15 == 415, "proposed320B prefix misses allowed local offset415")
    test("19CB0_shift6_countercase", 6*16+15 == 111 and by_addr[0x19cb0]["raw_potential_access"]["offset_from_symbol"] == 16,
         "actual offsets16..111 differ from prefix0..95")
    test("19D10_descriptor_mask_not_address_mask", (255<<4)+15 == 4095, "raw row255 survives to address even if descriptor uses row&7")
    test("GP328_postread_mask_countercase", 17+255+1 == 273, "AND15 after read cannot justify34B")
    test("GP184_U8_countercase", 255*2+2 == 512, "no pre-read<=3 guard for an8B table")
    test("GP370_postread_rem_countercase", 255*4+4 == 1024, "REM7 after LW cannot justify28B")
    test("BLE_loop4_not_state2_guard", (2*3+255)*6+6 == 1572, "position<4 does not establish state<2")
    test("U16_tables_need_width2", [by_addr[x]["candidate_window"]["bytes"] for x in (0x1a0c8,0x1a0ec,0x1a110)] == [34,34,106],
         "producer count17/17/53 plus guarded LHU consumer, not17/17/53 byte arrays")
    test("199FC_source_is_only110_operand", by_addr[0x199fc]["length_operand"] == 110 and by_addr[0x199fc]["native_or_physical_success_proved"] is False,
         "call/copy proof does not prove flash contents, successful transfer or authorization outcome")
    mutant=copy.deepcopy(records)
    next(x for x in mutant if x["original_point"] == 0x1a7d8)["candidate_window"]["offset_from_symbol"]=0
    def exact_policy(rows):
        b={r["original_point"]:r for r in rows}
        return b[0x1a7d8]["candidate_window"] == {"start":0x1a7d9,"end_exclusive":0x1a7e0,"bytes":7,"offset_from_symbol":1}
    test("mutated_offset_policy_rejected", exact_policy(records) and not exact_policy(mutant), "host metadata mutation, not firmware fuzzing")
    return {"schema":"R76-bounded-host-range-countercases","passed":True,"checks":len(tests),"failures":0,
            "tests":tests,"target_executed":False,"firmware_emulated":False,"new_data_read":False,
            "network":False,"hardware":False}


def collect():
    docs, guards = load_inputs()
    rows, origins = row_index(docs)
    records, counts, union, used = build(docs, rows, origins)
    header_lines=docs["public_header"].splitlines()
    selected_header_lines=[2,3,4,5,7,8,9,10,13,14,2713,2714,2716,2717,2719,2720,2721,2725,2773,2776,2777,3990,3991,4619,4659]
    assert "0x00040000" in header_lines[2714-1]
    assert "LIB_FLASH_BASE_ADDRESSS+0x34" in header_lines[2721-1]
    assert "BLE_LIB_JT(2)" in header_lines[2773-1] and "TRUE - same" in header_lines[2773-1]
    assert "BLE_LIB_JT(6)" in header_lines[2777-1]
    assert "BLE_LIB_JT(63)" in header_lines[3991-1]
    assert "BLE_LIB_JT(92)" in header_lines[4619-1]
    assert "BLE_LIB_JT(95)" in header_lines[4659-1]
    contract = {"schema":"R76-independent-data-extent-contract","passed":True,
        "baseline_round":75,"baseline_manifest_sha256":BASELINE_SHA,"baseline_product_members":421,
        "baseline_model_inputs":273,"scope":"40 data/untyped plus separate199FC address =41 symbols",
        "category_counts":dict(counts),"candidate_window_count":30,"candidate_union_bytes":545,
        "selected_window_proposal_bytes":546,"extra_unobserved_numeric_origin_prefix_bytes":1,
        "candidate_union":union,"records":records,
        "limits":["Candidate windows are operand/read needs, not original object or recovered C type proof.",
                  "ROM slots, successful memory effects and actual ROM ABI remain external obligations.",
                  "Raw byte-domain bounds are not evidence that a small table object has that size.",
                  "No data payload, ROM, initializer, identity value or actual device was read.",
                  "No hardware readiness, OTA completion, authorization check outcome or native BIN is claimed."],
        "target_ready":False,"product_modified":False,"data_window_admission_performed":False}
    evidence = {"schema":"R76-retained-code-only-evidence","inputs":guards,
        "baseline_frontier_claims":{"memory_sha256":docs["frontier"]["baseline_memory_sha256"],
            "platform_sha256":docs["frontier"]["baseline_platform_sha256"],"ELF_payloads_opened":False},
        "scope_preimage":docs["scope"],
        "frontier_historical_scope_sha256":docs["frontier"]["scope_sha256"],
        "frontier_scope_is_not_relabelled_to_current_append":True,
        "public_reference":{"origin":docs["descriptor72_evidence"]["public_full_header_origin"],
            "selected_lines":[{"line":i,"text":header_lines[i-1]} for i in selected_header_lines],
            "slot_formula":"0x40000+0x34+4*JT_index; cached header model only",
            "slot_checks":{"JT2":0x4003c,"JT5":0x40048,"JT6":0x4004c,"JT63":0x40130,"JT92":0x401a4,"JT95":0x401b0},
            "does_not_prove_physical_ROM_or_descriptor_extent":True},
        "rows":[dict(rows[a],origins=sorted(set(origins[a]))) for a in sorted(used)],
        "row_count":len(used),"whole_original_or_data_payload_opened":False,
        "new_original_code_read":False,"target_compiled":False,"target_executed":False,
        "firmware_emulated":False,"network":False,"hardware":False}
    validation=finite_countercases(records)
    prior_validation=HERE/"validation.json"
    if prior_validation.exists():
        validation["collector_history"]=json.loads(prior_validation.read_text(encoding="utf-8")).get("collector_history",[])
    return contract,evidence,validation


def seal():
    assert not (HERE/"final-audit.json").exists(), "sealed package is immutable"
    expected={"README.md","audit.py","contract.json","evidence.json","validation.json"}
    assert {p.name for p in HERE.iterdir() if p.is_file()} == expected
    inputs=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"))["inputs"]
    for x in inputs:
        p=Path(x["path"])
        assert p.stat().st_size==x["bytes"] and sha(p.read_bytes())==x["sha256"], x["key"]
    members=[{"path":n,"bytes":(HERE/n).stat().st_size,"sha256":sha((HERE/n).read_bytes())} for n in sorted(expected)]
    final={"schema":"R76-independent-data-extent-final-audit","passed":True,"sealed":True,
        "phase":"R76 retained-code extent research; actual product remains delivered R75 at seal",
        "baseline_manifest_sha256":BASELINE_SHA,"members":members,"input_guards":inputs,
        "non_build_files_including_this_receipt":6,"target_ready":False,
        "forbidden_data_or_original_bytes_read":False,"target_executed":False,"network":False,"hardware":False}
    save("final-audit.json",final)
    for x in members:
        assert sha((HERE/x["path"]).read_bytes())==x["sha256"]
    p=HERE/"final-audit.json"
    print(json.dumps({"sealed":True,"path":str(p),"bytes":p.stat().st_size,"sha256":sha(p.read_bytes()),"files":6}))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--seal",action="store_true")
    ap.add_argument("--verify",action="store_true")
    args=ap.parse_args()
    if args.verify:
        final=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"))
        assert final["sealed"] is True
        for x in final["members"]:
            p=HERE/x["path"]
            assert p.stat().st_size==x["bytes"] and sha(p.read_bytes())==x["sha256"], x["path"]
        assert len(list(HERE.iterdir()))==6
        print(json.dumps({"sealed_members_verified":5,"receipt_read":True,"package_files":6,
                          "current_mutable_inputs_reverified":False,"writes":0}))
        return
    if args.seal:
        seal()
        return
    assert not (HERE/"final-audit.json").exists(), "sealed package must not be rewritten"
    c,e,v=collect()
    save("contract.json",c)
    save("evidence.json",e)
    save("validation.json",v)
    print(json.dumps({"passed":True,"names":len(c["records"]),"candidate_windows":30,"candidate_bytes":545,
                      "raw_bounds_deferred":7,"ABI_unknown":4,"code_rows":e["row_count"],"host_checks":v["checks"]}))


if __name__=="__main__":
    main()
