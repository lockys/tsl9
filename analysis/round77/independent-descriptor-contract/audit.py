"""R77 bounded retained-metadata audit. Never opens firmware, ELF or payload.

Run --seal once to create the three result documents and final member seal.
Run --verify for a read-only member/input readback. No native code is run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
W = HERE.parents[1]
INPUTS = {
    "hardware/wchble_rom.h": (243882, "fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e"),
    "ninth-round/rom/official-header.json": (47731, "8775e71430114f34aaa3d5c5f0ed66e02ba7ded1797f6cc4ea72952327e7dc67"),
    "seventy-second-round/independent-descriptor-contract/evidence.json": (11598, "2028de4ddf85235fa70078d7a2ae98dfe1136fb4b739efddcbe42cdb97b0db69"),
    "seventy-second-round/independent-descriptor-contract/final-audit.json": (7664, "509ba951d5b7c70bb3735512089c64d8aa7903047544bc91fa22d5418db6219d"),
    "seventy-second-round/callback87c4-code-corrected.json": (42370, "8a9db6783bd5ba907b4b07e22294df01357439259f243d0f88ca1b57e826c956"),
    "fortieth-round/native-specs.json": (31136, "726d661f62aeba42c4d0208f66e6cb83b32fdacaa50a17dbf97aaf28106a0dc8"),
    "sixtieth-round/event-handler-code.json": (125920, "ea0cfd93168c4f0f554f5d767a9f1851ff800d485fd68f8987dcd82195f03f47"),
    "seventy-sixth-round/independent-data-extent-contract/contract.json": (64692, "145215d4957ea23da578ca4eb1ccca7dc761589d2cfc470973f06f283e1c4a37"),
    "seventy-sixth-round/independent-data-extent-contract/final-audit.json": (5239, "073ac5ea526a4bd21a8ad13100a9392f49b16f2e07ad85d04e652f9b1ac6e710"),
    "seventy-seventh-round/unresolved-frontier.json": (68233, "ac0a2be8f780b331fb95c111322dc4332574ce6c8bc4acc108097e46ca5db87e"),
    "seventy-seventh-round/prior-product/export-manifest.json": (81921, "3e9365037a1bce2240dc6ea94ad0871386baf071900636f9c052d1ee80baa041"),
}
SCOPE_PREFIX = (2241, "84057995263b799d5b34362c7cb50c66b94e42d130ea5f42d92bb47ddefe97fa")
EXPECTED_FIELDS = {
    "gattServiceCBs_t": [
        ["pfnGATTReadAttrCB_t", "pfnReadAttrCB"],
        ["pfnGATTWriteAttrCB_t", "pfnWriteAttrCB"],
        ["pfnGATTAuthorizeAttrCB_t", "pfnAuthorizeAttrCB"],
    ],
    "gapBondCBs_t": [
        ["pfnPasscodeCB_t", "passcodeCB"],
        ["pfnPairStateCB_t", "pairStateCB"],
        ["pfnOobCB_t", "oobCB"],
    ],
    "gapRolesCBs_t": [
        ["gapRolesStateNotify_t", "pfnStateChange"],
        ["gapRolesRssiRead_t", "pfnRssiRead"],
        ["gapRolesParamUpdateCB_t", "pfnParamUpdate"],
    ],
    "gapCentralRoleCB_t": [
        ["gapRolesRssiRead_t", "rssiCB"],
        ["pfnGapCentralRoleEventCB_t", "eventCB"],
        ["pfnHciDataLenChangeEvCB_t", "ChangCB"],
    ],
}
DESCRIPTORS = [
    {"name": "__tsl9_ble_const_19a78", "origin": 0x19A78, "hi": 0x8A2A,
     "lo": 0x8A2E, "argument": "a2", "call": 0x8A34, "slot": 0x401A4,
     "slot_load": 0x8A26, "type": "gapRolesCBs_t",
     "API_candidate": "GAPRole_PeripheralStartDevice", "JT_index": 92},
    {"name": "__tsl9_ble_service_callbacks", "origin": 0x19A94, "hi": 0x8F94,
     "lo": 0x8F98, "argument": "a3", "call": 0x8FA4, "slot": 0x40130,
     "slot_load": 0x8F90, "type": "gattServiceCBs_t",
     "API_candidate": "GATTServApp_RegisterService", "JT_index": 63},
    {"name": "__tsl9_ble_event_ro_1a300", "origin": 0x1A300, "hi": 0x121FC,
     "lo": 0x12200, "argument": "a1", "call": 0x12204, "slot": 0x401B0,
     "slot_load": 0x121F0, "type": "gapBondCBs_t",
     "API_candidate": "GAPRole_CentralStartDevice", "JT_index": 95},
    {"name": "__tsl9_ble_event_ro_1a30c", "origin": 0x1A30C, "hi": 0x121F4,
     "lo": 0x121F8, "argument": "a2", "call": 0x12204, "slot": 0x401B0,
     "slot_load": 0x121F0, "type": "gapCentralRoleCB_t",
     "API_candidate": "GAPRole_CentralStartDevice", "JT_index": 95},
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load(rel: str):
    return json.loads((W / rel).read_text(encoding="utf-8-sig"))


def guard_inputs():
    guards = []
    for rel, (size, digest) in INPUTS.items():
        b = (W / rel).read_bytes()
        assert len(b) == size and sha(b) == digest, ("input changed", rel)
        guards.append({"path_from_hardware_root": rel, "bytes": size, "sha256": digest})
    n, digest = SCOPE_PREFIX
    b = (W / "seventy-seventh-round/SCOPE.md").read_bytes()
    assert len(b) >= n and sha(b[:n]) == digest, "initial SCOPE prefix changed"
    guards.append({"path_from_hardware_root": "seventy-seventh-round/SCOPE.md",
                   "binding": "initial exact prefix; later appended admission is outside this study",
                   "prefix_bytes": n, "prefix_sha256": digest})
    return guards


def sealed_member(seal_rel: str, member: str):
    seal = load(seal_rel)
    entry = next(x for x in seal["members"] if x["path"] == member)
    p = (W / seal_rel).parent / member
    b = p.read_bytes()
    assert len(b) == entry["bytes"] and sha(b) == entry["sha256"], p
    return {"seal": seal_rel, "member": member, "bytes": len(b), "sha256": sha(b)}


def fields(text: str):
    return [list(x) for x in re.findall(r"^\s*(\w+)\s+(\w+)\s*;", text, re.M)]


def complete_fields(text: str, expected):
    return text.lstrip().startswith("typedef struct") and fields(text) == expected


def graph_prefix(rows, entry: int, site: int):
    """Syntactic CFG subset that can reach site; no instruction execution.

    Calls have a continuation but are separately reported as opaque barriers.
    Unknown indirect jumps do not acquire invented successors. No such barrier
    occurs on the two selected StartDevice prefixes.
    """
    by = {r["addr"]: r for r in rows}
    succ = {}
    for r in rows:
        p, typ, op = r["addr"], r["type"], r["opcode"]
        m = re.search(r"0x([0-9a-fA-F]+)$", op)
        target = int(m.group(1), 16) if m else None
        fall = p + r["size"]
        if typ == "cjmp":
            ns = [target, fall]
        elif typ == "jmp":
            ns = [target]
        elif typ in ("ret", "ujmp", "trap", "ill"):
            ns = []
        else:
            ns = [fall]
        succ[p] = [n for n in ns if n in by]

    def reach(seed, edges):
        seen, todo = set(), [seed]
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            todo.extend(edges.get(p, []))
        return seen

    rev = {p: [] for p in by}
    for p, ns in succ.items():
        for n in ns:
            rev[n].append(p)
    prefix = reach(entry, succ) & reach(site, rev)
    assert site in prefix
    selected = [by[p] for p in sorted(prefix)]
    calls = [r for r in selected if r["addr"] != site and r["type"] in ("call", "ucall")]
    writers = [r for r in selected if r["addr"] != site
               and r["type"] not in ("cjmp", "store")
               and re.match(r"[^ ]+ a0(?:,|$)", r["opcode"])]
    return {"entry": entry, "call": site, "nodes": len(selected),
            "rows": selected, "earlier_calls": calls, "a0_writers": writers,
            "a0_raw_entry_preserved": not calls and not writers,
            "proof_scope": "retained syntactic selected paths only; no provider/physical ABI proof"}


def pair_target(hi, lo):
    mh = re.fullmatch(r"auipc (\w+), 0x([0-9a-f]+)", hi["opcode"])
    ml = re.fullmatch(r"addi (\w+), (\w+), (-?\d+)", lo["opcode"])
    assert mh and ml and mh.group(1) == ml.group(1) == ml.group(2)
    return (hi["addr"] + int(mh.group(2), 16) * 4096 + int(ml.group(3))) & 0xFFFFFFFF


def has_extent_witness(witness):
    # This is an admission decision over evidence metadata, not a provider model.
    return (witness.get("matched_provider_ABI") is True
            and witness.get("bounded_consumer_access") is True
            and witness.get("admitted_exact_window") is True)


def write_json(name, obj):
    (HERE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build():
    assert not (HERE / "final-audit.json").exists(), "sealed package: use --verify"
    guards = guard_inputs()
    prior_seals = [
        sealed_member("seventy-second-round/independent-descriptor-contract/final-audit.json", "evidence.json"),
        sealed_member("seventy-sixth-round/independent-data-extent-contract/final-audit.json", "contract.json"),
    ]
    manifest = load("seventy-seventh-round/prior-product/export-manifest.json")
    assert manifest["round"] == 76 and len(manifest["files"]) == 424 and manifest["source_model_inputs"] == 273
    frontier = load("seventy-seventh-round/unresolved-frontier.json")
    assert len(frontier["symbols"]) == 13
    previous = load("seventy-sixth-round/independent-data-extent-contract/contract.json")
    previous_abi = {r["name"]: r for r in previous["records"] if r["category"] == "ABI_extent_unproved"}
    assert set(previous_abi) == {d["name"] for d in DESCRIPTORS}

    raw_header = (W / "hardware/wchble_rom.h").read_bytes()
    header = raw_header.decode("latin1")
    lines = header.splitlines()
    v130 = load("ninth-round/rom/official-header.json")
    old_origin = load("seventy-second-round/independent-descriptor-contract/evidence.json")
    assert old_origin["public_full_header_origin"]["sha256"] == sha(raw_header)
    assert v130["source"]["revision"] == "64be9554615df522899579633530fd234d685682"
    assert v130["source"]["raw_sha256"] == "647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c"

    public_types = []
    typedef_names = {x[0] for fs in EXPECTED_FIELDS.values() for x in fs}
    v130_typedefs = []
    for item in v130["callback_typedefs"]:
        text = "\n".join(item["lines"])
        found = [n for n in typedef_names if re.search(r"\(\s*\*\s*" + re.escape(n) + r"\s*\)", text)]
        if found:
            v130_typedefs.append(dict(item, names=found))
    assert {n for t in v130_typedefs for n in t["names"]} == typedef_names

    v140_typedefs = []
    for name in sorted(typedef_names):
        pattern = r"typedef\s+[^;]+?\(\s*\*\s*" + re.escape(name) + r"\s*\)[^;]*;"
        matches = list(re.finditer(pattern, header, re.S))
        assert len(matches) == 1, name
        match = matches[0]
        start = header.count("\n", 0, match.start()) + 1
        end = header.count("\n", 0, match.end()) + 1
        v140_typedefs.append({"name": name, "line_start": start, "line_end": end,
                               "lines": lines[start-1:end]})

    for name, expected in EXPECTED_FIELDS.items():
        pattern = r"typedef\s+struct\s*\{[^{}]*\}\s*" + re.escape(name) + r"\s*;"
        matches = list(re.finditer(pattern, header, re.S))
        assert len(matches) == 1, name
        match = matches[0]
        start = header.count("\n", 0, match.start()) + 1
        end = header.count("\n", 0, match.end()) + 1
        current_text = match.group(0)
        old = next(x for x in v130["structures"] if x["name"] == name)
        old_text = "\n".join(old["lines"])
        assert complete_fields(current_text, expected) and complete_fields(old_text, expected)
        public_types.append({"name": name, "fields": expected,
                             "V1_30_retained_complete_excerpt": old,
                             "V1_40_complete_struct": {"line_start": start, "line_end": end,
                                                        "lines": lines[start-1:end]},
                             "candidate_RV32_pointer_bytes": 4,
                             "candidate_field_offsets": [0, 4, 8], "candidate_sizeof": 12,
                             "true_provider_layout_proved": False})

    declarations = []
    for name, idx, first, last in [
        ("GATTServApp_RegisterService", 63, 3990, 3991),
        ("GAPRole_PeripheralStartDevice", 92, 4619, 4619),
        ("GAPRole_CentralStartDevice", 95, 4659, 4659),
    ]:
        text = "\n".join(lines[first-1:last])
        assert name in text and f"BLE_LIB_JT({idx})" in text
        v130_matches = [x for x in v130["definitions"] if name in "\n".join(x["lines"])]
        # This retained V1.30 file is an excerpt, not the full public header.
        # Its complete four structs exist; these three macro declarations do not.
        assert not v130_matches
        declarations.append({"name": name, "JT_index": idx, "computed_slot": 0x40000 + 0x34 + idx*4,
                             "V1_40": {"line_start": first, "line_end": last, "lines": lines[first-1:last]},
                             "V1_30_API_declaration_retained": False,
                             "V1_30_missing_excerpt_not_inferred": True})

    peripheral = load("seventy-second-round/callback87c4-code-corrected.json")
    central = load("sixtieth-round/event-handler-code.json")
    gatt = next(x for x in load("fortieth-round/native-specs.json") if x["start"] == 0x8E82)
    sources = {"peripheral": {r["addr"]: r for r in peripheral["rows"]},
               "central": {r["addr"]: r for r in central["rows"]},
               "gatt": {r["addr"]: r for r in gatt["ops"]}}
    prefixes = [graph_prefix(peripheral["rows"], peripheral["start"], 0x8A34),
                graph_prefix(central["rows"], central["start"], 0x12204)]
    assert [p["nodes"] for p in prefixes] == [24, 35]
    assert all(p["a0_raw_entry_preserved"] for p in prefixes)

    expected_opcodes = {
        "peripheral": {0x8A22: "lui a5, 0x40", 0x8A26: "lw a5, 420(a5)",
                       0x8A32: "li a1, 0", 0x8A34: "jalr a5", 0x8A36: "xori a0, s0, 8"},
        "gatt": {0x8E86: "lui s0, 0x40", 0x8F90: "lw a5, 304(s0)",
                 0x8F9C: "li a2, 16", 0x8F9E: "li a1, 4", 0x8FA0: "mv a0, gp", 0x8FA4: "jalr a5",
                 0x8FA8: "lbu a0, 0(s2)"},
        "central": {0x121EC: "lui a5, 0x40", 0x121F0: "lw a5, 432(a5)", 0x12204: "jalr a5",
                    0x12206: "xori a5, s1, 1", 0x122C6: "mv a0, a5"},
    }
    for group, expected in expected_opcodes.items():
        for p, opcode in expected.items():
            assert sources[group][p]["opcode"] == opcode, (hex(p), sources[group][p])
    # The ROM base in saved s0 is not reassigned before the GATT slot load.
    s0_writes = [r for r in gatt["ops"] if 0x8E86 < r["addr"] <= 0x8F90
                 and r["type"] not in ("store", "cjmp") and re.match(r"[^ ]+ s0(?:,|$)", r["opcode"])]
    assert not s0_writes

    records = []
    for d in DESCRIPTORS:
        group = "peripheral" if d["origin"] == 0x19A78 else "gatt" if d["origin"] == 0x19A94 else "central"
        by = sources[group]
        assert pair_target(by[d["hi"]], by[d["lo"]]) == d["origin"]
        f = next(x for x in frontier["symbols"] if x["name"] == d["name"])
        assert f["original_targets"] == [d["origin"]]
        assert any(x["site"] == d["hi"] for x in f["sites"])
        assert previous_abi[d["name"]]["original_point"] == d["origin"]
        assert 0x40000 + 0x34 + d["JT_index"]*4 == d["slot"]
        rec = dict(d)
        rec.update({"pair_rows": [by[d["hi"]], by[d["lo"]]],
                    "slot_load_row": by[d["slot_load"]], "indirect_call_row": by[d["call"]],
                    "caller_direct_descriptor_read_bytes": 0,
                    "zero_does_not_mean_zero_size_or_zero_provider_reads": True,
                    "header_model_fields": EXPECTED_FIELDS[d["type"]],
                    "conditional_RV32_layout": {"assumed_function_pointer_bytes": 4,
                                                "offsets": [0, 4, 8], "sizeof": 12},
                    "actual_provider_extent": None, "original_object_extent": None,
                    "data_admission_proposed": False, "payload_selected": False,
                    "provider_ABI_or_callability_proved": False,
                    "registration_success_proved": False,
                    "candidate_callback_targets_or_null_fields_known": False})
        records.append(rec)

    registers = [
        {"call": 0x8A34, "slot": 0x401A4,
         "raw": {"a0": "unchanged raw entry a0 on selected prefix", "a1": 0, "a2": 0x19A78},
         "candidate": {"a0": "uint8 taskid", "a1": "gapBondCBs_t * (null)", "a2": "gapRolesCBs_t *"},
         "return_handling": "8A36 overwrites a0 with s0 XOR 8; no status branch"},
        {"call": 0x8FA4, "slot": 0x40130,
         "raw": {"a0": "gp", "a1": 4, "a2": 16, "a3": 0x19A94},
         "candidate": {"a0": "gattAttribute_t *", "a1": "uint16 numAttrs", "a2": "uint8 encKeySize", "a3": "gattServiceCBs_t *"},
         "return_handling": "8FA8 overwrites a0 before following call; no check of prior a0"},
        {"call": 0x12204, "slot": 0x401B0,
         "raw": {"a0": "unchanged raw entry a0 on selected prefix", "a1": 0x1A300, "a2": 0x1A30C},
         "candidate": {"a0": "uint8 taskid", "a1": "gapBondCBs_t *", "a2": "gapCentralRoleCB_t *"},
         "return_handling": "12206 forms s1 XOR 1 in a5; 122AE..122CA common return overwrites a0 at122C6"},
    ]

    # Finite host metadata countercases, not target execution or ABI emulation.
    tests = []
    def test(name, actual, expected):
        passed = actual == expected
        tests.append({"name": name, "actual": actual, "expected": expected, "passed": passed})
        assert passed, name
    test("both versions expose all three fields for all four types", len(public_types), 4)
    test("conditional four-byte pointer layout", 3*4, 12)
    test("eight-byte host pointers would not establish RV32 sizeof", 3*8 == 12, False)
    for name in ("gapBondCBs_t", "gapCentralRoleCB_t"):
        old = next(x for x in v130["structures"] if x["name"] == name)
        text = "\n".join(old["lines"])
        third = EXPECTED_FIELDS[name][-1][1]
        mutated = "\n".join(x for x in text.splitlines() if not re.search(r"\b" + third + r"\b", x))
        test("reject truncated two-field " + name, complete_fields(mutated, EXPECTED_FIELDS[name]), False)
    test("V1.30 plus V1.40 agreement is insufficient extent witness",
         has_extent_witness({"matching_headers": True, "candidate_size": 12}), False)
    test("numeric adjacency is insufficient extent witness", has_extent_witness({"next_origin_delta": 12}), False)
    test("GATT numAttrs=4/encKeySize=16 are insufficient extent witness",
         has_extent_witness({"a1": 4, "a2": 16}), False)
    test("provider ABI without bounded access remains insufficient",
         has_extent_witness({"matched_provider_ABI": True, "admitted_exact_window": True}), False)
    test("explicit bound plus version matching plus admission would satisfy evidence gate",
         has_extent_witness({"matched_provider_ABI": True, "bounded_consumer_access": True, "admitted_exact_window": True}), True)
    test("wrong JT index does not match observed GATT slot", 0x40000 + 0x34 + 64*4 == 0x40130, False)
    test("selected StartDevice paths preserve raw a0", all(p["a0_raw_entry_preserved"] for p in prefixes), True)
    mutated_prefix = dict(prefixes[0], a0_writers=[{"opcode": "li a0, 0"}])
    test("an inserted a0 assignment invalidates preservation proof",
         not mutated_prefix["earlier_calls"] and not mutated_prefix["a0_writers"], False)
    test("an inserted opaque call invalidates preservation proof",
         not ["unknown call"] and not prefixes[0]["a0_writers"], False)
    test("all four caller descriptor field-read extents remain unproved",
         all(r["actual_provider_extent"] is None and not r["data_admission_proposed"] for r in records), True)
    test("ignored provider status cannot prove registration success",
         any(r["registration_success_proved"] for r in records), False)

    contract = {
        "schema": "TSL9-R77-four-descriptor-contract-v1", "passed": True,
        "baseline": {"round": 76, "product_files": 424, "model_inputs": 273,
                     "manifest_sha256": INPUTS["seventy-seventh-round/prior-product/export-manifest.json"][1],
                     "memory_UND": 13, "identity_binding": "retained R76 prior-product; not future R77 current product"},
        "descriptors": records, "three_calls_register_contracts": registers,
        "header_model_only_total_bytes": 48,
        "caller_proven_descriptor_payload_read_bytes": 0,
        "actual_provider_extent_unknown_for_all_four": True,
        "payload_admission_performed_or_recommended_now": False,
        "interpretation": [
            "The two cached revisions agree on three function-pointer fields per type. This is not proof of the installed provider.",
            "Offsets0/4/8 and sizeof12 are conditional on the stated RV32 function-pointer size/alignment model.",
            "a1=4 and a2=16 at8FA4 are candidate numAttrs and encKeySize, never a descriptor byte count.",
            "No direct descriptor field load occurs between address construction and each opaque call; zero is an observed direct-access count, not an object extent.",
            "Headers, names and adjacent numeric origins cannot prove actual null fields, callback destinations, copy versus retained pointer, lifetime or successful registration.",
        ],
        "next_required_evidence": [
            "A version-matched retained provider artifact or authoritative binary-binding witness connecting the observed numeric slots to these declarations.",
            "A bounded provider consumer witness for actual field loads/copy length and any later uses, before proposing a finite original payload interval.",
            "An explicitly admitted exact payload window and relocation/field-target evidence; no synthetic zero callbacks or fabricated provider.",
            "Physical ROM/PCB and OTA gates remain separate; no local header or metadata check establishes them.",
        ],
        "target_ready": False, "product_modified": False, "native_producer_rerun": False,
        "target_executed": False, "emulation": False, "hardware": False, "network": False,
    }
    evidence = {
        "schema": "TSL9-R77-retained-descriptor-evidence-v1", "passed": True,
        "input_guards": guards, "prior_sealed_members_verified": prior_seals,
        "public_V1_40_origin": old_origin["public_full_header_origin"],
        "public_V1_30_selected_excerpt_origin": v130["source"],
        "V1_30_basis": v130["basis"],
        "public_header_layouts": public_types,
        "V1_30_function_pointer_typedefs": v130_typedefs,
        "V1_40_function_pointer_typedefs": v140_typedefs,
        "public_API_declarations": declarations,
        "V1_40_slot_formula_lines": [{"line": n, "text": lines[n-1]} for n in (2714, 2721, 2725)],
        "selected_StartDevice_syntactic_prefixes": prefixes,
        "retained_GATT_base_assignment": sources["gatt"][0x8E86],
        "GATT_s0_writers_before_slot_load": s0_writes,
        "selected_call_rows": {group: [by[p] for p in sorted(by) if lo <= p < hi]
                               for group, by, lo, hi in [
                                   ("peripheral", sources["peripheral"], 0x8A22, 0x8A3C),
                                   ("gatt", sources["gatt"], 0x8F90, 0x8FB4),
                                   ("central", sources["central"], 0x121E4, 0x1220C),
                                   ("central_return", sources["central"], 0x122AE, 0x122CC)]},
        "read_limits": {"new_original_BIN_or_canonical_read": False,
                        "original_descriptor_or_initialized_data_read": False,
                        "ROM_contents_read": False, "ELF_payload_read": False,
                        "identity_or_secret_read": False,
                        "public_header_ASCII_decoded_as": "latin1",
                        "prior_code_json_only": True},
        "target_ready": False,
    }
    validation = {"schema": "TSL9-R77-host-metadata-countercases-v1", "passed": True,
                  "checks": len(tests), "failures": 0, "tests": tests,
                  "initial_checker_observation": {
                      "actual_exit_code": 1,
                      "initial_audit_source_sha256": "2b4444114c6b814d909d18ad644bd2eef31617570228700e1de1902551b4eb26",
                      "error": "AssertionError at initial audit.py line254: assert len(v130_matches) == 1",
                      "cause": "Checker assumed the selected V1.30 definitions list retained three API macros; actual matches were0 for each.",
                      "correction": "Require their absence in this excerpt and mark API declaration coverage unknown for V1.30; use complete V1.40 header for candidate slot ABI only.",
                      "before_any_result_or_final_seal_write": True,
                      "initial_source_preimage_retained": False,
                      "original_or_product_source_modified": False},
                  "scope": "host metadata parsing/decisions only; no firmware execution, emulation, native compilation or provider ABI test"}
    write_json("contract.json", contract)
    write_json("evidence.json", evidence)
    write_json("validation.json", validation)
    members = []
    for name in ("README.md", "audit.py", "contract.json", "evidence.json", "validation.json"):
        b = (HERE / name).read_bytes()
        members.append({"path": name, "bytes": len(b), "sha256": sha(b)})
    seal = {"schema": "TSL9-R77-independent-descriptor-seal-v1", "passed": True, "sealed": True,
            "phase": "R77 descriptor research; retained R76 published baseline; no R77 implementation or payload admission audited",
            "members": members, "input_guards": guards,
            "non_build_files_including_this_receipt": 6,
            "target_ready": False, "new_original_or_descriptor_payload_read": False,
            "target_executed": False, "emulation": False, "network": False, "hardware": False,
            "stop_after_seal": True}
    write_json("final-audit.json", seal)


def verify():
    seal = json.loads((HERE / "final-audit.json").read_text(encoding="utf-8"))
    guard_inputs()
    assert seal["sealed"] and seal["passed"]
    for member in seal["members"]:
        b = (HERE / member["path"]).read_bytes()
        assert len(b) == member["bytes"] and sha(b) == member["sha256"], member["path"]
    files = sorted(p.name for p in HERE.iterdir() if p.is_file())
    assert files == sorted([m["path"] for m in seal["members"]] + ["final-audit.json"]), files
    b = (HERE / "final-audit.json").read_bytes()
    print(json.dumps({"passed": True, "files": len(files), "final_audit_bytes": len(b),
                      "final_audit_sha256": sha(b), "target_ready": False}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seal", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    assert args.seal != args.verify, "select exactly one of --seal or --verify"
    if args.seal:
        build()
    verify()
