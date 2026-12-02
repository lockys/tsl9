"""R67 caller/reference evidence only; never reads identity values or original BIN."""
import hashlib
import json
import re
import runpy
from pathlib import Path

BASE = Path("apk-analysis/tsl9-function-hardware")
OWN = BASE / "sixty-seventh-round/independent-identity-callers"
PRIOR = BASE / "sixty-sixth-round"
GUARDS = {}


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    row = {"path": path.as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    GUARDS[row["path"]] = row
    return row


def load(path):
    identity(path)
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def audit():
    admission = BASE / "sixty-seventh-round/scope-admission.md"
    identity(admission)
    reader_path = BASE / "sixty-seventh-round/identity-reader-code.json"
    reader = load(reader_path)
    assert reader["passed"] and (reader["start"], reader["end_exclusive"], reader["bytes"], reader["instructions"]) == (0x18caa, 0x18cdc, 50, 14)
    assert not reader["actual_UID_or_data_or_ROM_or_other_body_read"]
    assert reader["external"] == []
    manifest_path = PRIOR / "model-root/export-manifest.json"
    manifest = load(manifest_path)
    assert identity(manifest_path)["sha256"] == "e3353091e572d32f8a0d13571cd3add5169e06dd465daae91c26b9299b2571c4"
    assert len(manifest["files"]) == 374 and manifest["source_model_inputs"] == 253
    source_rows = []
    sources = {}
    for round_name in ("fifty-ninth-round", "sixty-sixth-round"):
        root = BASE / round_name / "model-root/experiments/tsl9-contract-model"
        rows = {name: identity(root / name) for name in ("src/target_ble_hal_init.c", "src/target_ble_hal_init.h", "verify-target-ble-hal-init-native.ps1")}
        source_rows.append({"round": round_name, "sources": rows})
        sources[round_name] = (root / "src/target_ble_hal_init.c").read_text(encoding="utf-8-sig")
    for key in source_rows[0]["sources"]:
        assert source_rows[0]["sources"][key]["sha256"] == source_rows[1]["sources"][key]["sha256"]
    assert sources["fifty-ninth-round"] == sources["sixty-sixth-round"]
    text = sources["sixty-sixth-round"]
    ops = {int(pc, 16): {"instruction": insn, "line": text.count("\n", 0, match.start()) + 1}
           for match in re.finditer(r'"([^"\n]+) # original ([0-9a-f]+)\\n"', text)
           for insn, pc in [match.groups()] if 0x19736 <= int(pc, 16) < 0x1986a}
    assert len(ops) == 106
    expected = {
        0x1973c: "addi sp, sp, -96", 0x1974c: "sw ra, 92(sp)", 0x1973e: "sw s0, 88(sp)",
        0x1974e: "li a2, 21", 0x19758: "jalr a5", 0x1975a: "bnez a0, .Lhal58_1975e", 0x1975c: "j .Lhal58_1975c",
        0x1978a: "addi a0, sp, 16", 0x1978c: "jalr a5", 0x19796: "sw a5, 16(sp)",
        0x1979a: "sh a5, 20(sp)", 0x19800: "addi a0, sp, 8", 0x19808: "jal ra, tsl9_runtime_unported_18caa",
        0x1980c: "addi a4, sp, 16", 0x1980e: "li a5, 0", 0x19810: "li a3, 6",
        0x19812: "addi a2, sp, 8", 0x19814: "add a2, a2, a5", 0x19816: "lbu a2, 0(a2)",
        0x1981a: "addi a5, a5, 1", 0x1981c: "addi a4, a4, 1", 0x1981e: "sb a2, 23(a4)",
        0x19822: "bne a5, a3, .Lhal58_19812", 0x19826: "lw a5, 16(sp)",
        0x19828: "beqz a5, .Lhal58_19834", 0x1982a: "lhu a4, 20(sp)", 0x1982e: "lui a5, 0x1",
        0x19830: "bleu a5, a4, .Lhal58_19836", 0x19834: "j .Lhal58_19834",
        0x1983a: "lw a5, 164(a5)", 0x1983e: "addi a0, sp, 16", 0x19840: "jalr a5",
        0x19842: "beqz a0, .Lhal58_19846", 0x19844: "j .Lhal58_19844",
        0x1984c: "jal ra, tsl9_hal_ahb_gate_18e5a", 0x19858: "lw ra, 92(sp)", 0x1985a: "lw s0, 88(sp)",
        0x19866: "addi sp, sp, 96", 0x19868: "ret"}
    assert all(ops[pc]["instruction"] == instruction for pc, instruction in expected.items())
    assert not [row for pc, row in ops.items() if 0x1980c <= pc < 0x19826 and row["instruction"].startswith(("jal", "call"))]
    assert not [row for pc, row in ops.items() if 0x1980c <= pc < 0x1983e and re.search(r"\ba0\b", row["instruction"])]
    copy = [{"iteration": i, "source_sp_offset": 8 + i, "destination_sp_offset": 16 + (i + 1) + 23,
             "config_offset": (16 + i + 1 + 23) - 16} for i in range(6)]
    assert [r["destination_sp_offset"] for r in copy] == list(range(40, 46))
    helper = PRIOR / "independent-readonly-layout/analyze.py"
    identity(helper)
    metadata = runpy.run_path(str(helper), run_name="metadata_only")["elf_metadata"]
    native = []
    for round_name in ("fifty-ninth-round", "sixty-sixth-round"):
        for language in ("c", "cpp"):
            rp = BASE / round_name / f"platform-{language}.json"
            receipt = load(rp)
            obj = identity(receipt["object"])
            assert obj["sha256"] == receipt["object_sha256"] and obj["bytes"] == receipt["object_bytes"]
            meta = metadata(receipt["object"])
            body_matches = [(key, i, row) for key, rows in receipt.items() if key.endswith("_bodies") and isinstance(rows, list)
                            for i, row in enumerate(rows) if isinstance(row, dict) and row.get("original_va") == 0x19736]
            assert len(body_matches) == 1
            key, index, body = body_matches[0]
            assert body["actual_bytes"] == body["expected_bytes"] == 308
            assert body["compiled_normalized_sha256"] == body["original_normalized_sha256"] == "56912644a4c5e6ede91c72f436b8434438a62e9f0997c8609ba0095c569f37fe"
            calls = [(k, n, b, call) for k, rows in receipt.items() if k.endswith("_bodies") and isinstance(rows, list)
                     for n, b in enumerate(rows) if isinstance(b, dict) and "original_va" in b
                     for call in b.get("symbolic_jumps", []) if call["original_target"] == 0x18caa]
            assert len(calls) == 1
            _, _, caller, call = calls[0]
            assert caller["original_va"] == 0x19736 and call["offset"] == 210 and call["bytes"] == 4
            refs = [r for r in meta["relocations"] if r["symbol"] == "tsl9_runtime_unported_18caa"]
            assert len(refs) == 1 and refs[0]["type"] == 17 and refs[0]["offset"] == 210 and not refs[0]["defined"]
            native.append({"round": round_name, "language": language, "receipt": identity(rp), "object": obj,
                           "HAL_body_pointer": f"/{key}/{index}", "normalized_body_SHA": body["compiled_normalized_sha256"],
                           "HAL_bytes": 308, "sole_retained_direct_caller": "0x19736", "original_call_pc": "0x19808",
                           "identity_target_reference": refs[0]})
    r58 = load(BASE / "fifty-eighth-round/independent-rom-reference/reference-evidence-final.json")
    r59 = load(BASE / "fifty-ninth-round/independent-rom-inventory/inventory-evidence.json")
    public_path = BASE / "ninth-round/rom/official-examples.json"
    public = load(public_path)
    mcu = next(r for r in public["sources"] if r["url"].endswith("/MCU.c"))
    selected_public = [r for r in mcu["numbered_lines"] if 132 <= r["line"] <= 159]
    assert next(r["text"] for r in selected_public if r["line"] == 140).strip() == "FLASH_GetMACAddress(MacAddr);"
    assert "cfg.MacAddr[i] = MacAddr[i]" in next(r["text"] for r in selected_public if r["line"] == 143)
    assert "MacAddr[5 - i]" in next(r["text"] for r in selected_public if r["line"] == 135)
    header_path = BASE / "hardware/wchble_rom.h"
    header_id = identity(header_path)
    header_bytes = header_path.read_bytes()
    searches = {text: [i for i, line in enumerate(header_bytes.splitlines(), 1) if text.lower().encode() in line.lower()]
                for text in ("FLASH_GetMACAddress", "1FFFF7E8", "1FFFF7EC")}
    assert not any(searches.values())
    fields = r58["v130_config_reference"][0]
    assert any("MacAddr[6]" in text for text in fields["lines"])
    caller = {"kind": "R67-retained-identity-caller-contract", "phase": "R66 delivered baseline; R67 admitted code contract only",
        "baseline": {"manifest": identity(manifest_path), "members": 374, "model_inputs": 253,
                     "verification_parent_supplied": "5328ea2a688cf3f7448a1cbc56b82810f553a7eabc4aa3e29383bd5728fbcf5d", "destination_rehashed": False},
        "admission": identity(admission), "reader_code_guard": identity(reader_path),
        "reader_contract_parent_retained_metadata": {"start": "0x18caa", "end_exclusive": "0x18cdc", "bytes": 50, "ops": 14,
            "raw_code_SHA_from_parent_only": reader["raw_scope_sha256"], "numeric_source_addresses": ["0x1ffff7e8", "0x1ffff7ec"],
            "destination_bytes": 6, "actual_values_read": False, "original_BIN_or_canonical_opened": False},
        "source_identities": source_rows, "HAL_source_and_verifier_R59_R66_identical": True,
        "native_receipt_and_ELF_guards": native, "selected_caller_operands": [{"pc": hex(pc), **ops[pc]} for pc in sorted(expected)],
        "stack": {"frame_bytes": 96, "allocated_pc": "0x1973c", "released_pc": "0x19866",
                  "identity_destination_half_open": [8, 14], "config_half_open": [16, 80],
                  "copied_identity_config_half_open": [40, 46], "config_field_offsets": [24, 30],
                  "saved_s0_half_open": [88, 92], "saved_ra_half_open": [92, 96],
                  "all_offsets_relative_to_new_SP": True, "copy_iterations": copy,
                  "lifetime": "Both buffers remain inside the same96B frame through synchronous ROM400A4 invocation; frame is released only at19866.",
                  "external_retention_limit": "Caller passes a local cfg pointer. Whether resident ROM retains/copies it beyond return is not proved by static caller or public ABI."},
        "raw_order": ["RAM8 load→GP384 cache", "ROM4003C call with opaque version-address operand and rawlength21",
                      "raw nonzero return continues; zero self-loop1975C", "fresh register modifications", "ROM40048 operand(a0=sp+16,a1=0,a2=64)",
                      "config field/callback writes", "a0=sp+8→4B JAL18CAA at19808", "six ascending fresh LBU→SB copies toconfig+24",
                      "heap pointer nonzero and unsigned16 length>=4096; failure self-loop19834", "ROM400A4 call(&cfg)",
                      "raw zero return continues; nonzero self-loop19844", "AHBgate helper, IRQ register writes, restoreRA/S0/SP"],
        "identity_return_check": "No a0 use after18CAA until overwrite withsp+16 at1983E.19842 tests the later ROM400A4 result, not identity-reader success.",
        "unchanged_checks": [{"pc": "0x1975a", "condition": "raw a0!=0 continues; otherwise1975C self-loop"},
                             {"pc": "0x19828/0x19830", "condition": "pointer!=0 and unsigned16 length>=4096 continue; otherwise19834 self-loop"},
                             {"pc": "0x19842", "condition": "raw ROM400A4 a0==0 continues; otherwise19844 self-loop"}],
        "limits": ["Declaring/defining18CAA closes one known native direct dependency, not physical identity/provisioning validity.",
                   "No fake MAC/UID, zero-success provider, check bypass or actual hardware source read is introduced.",
                   "96B frame validity still depends on actual stack/RAM/link/ROM ABI; local range arithmetic alone is not physical safety proof.",
                   "Public MCU/config correspondence is a reference candidate; actual TSL9 chip/ROM/version and register semantics remain unproved."],
        "input_guards": sorted(GUARDS.values(), key=lambda r: r["path"])}
    reference = {"kind": "R67-offline-public-reference-and-hardware-limits", "public_container": identity(public_path),
        "public_MCU_origin": {k: mcu[k] for k in ("url", "revision", "bytes", "raw_sha256")},
        "retained_public_lines": selected_public, "public_config_reference": fields,
        "reference_config_candidate": {"assumption": "RV32 natural layout, four-byte pointers; reference naming only",
            "config_bytes": 64, "MacAddr_half_open": [24, 30], "caller_agrees_at_config_offset24": True},
        "public_header": header_id, "bounded_ASCII_search": searches,
        "search_limit": "Only existing public wchble_rom.h was searched; absence here does not exclude a FLASH driver elsewhere.",
        "initial_observation": {"operation": "public header UTF-8 text lookup", "result": "UnicodeDecodeError at byte52154 (0xa1)",
            "recovery": "bounded same-file ASCII-byte search; no re-download, install, network or target access", "false_negative_claim_before_recovery": False},
        "R59_ROM_population_conclusion_reused": r59["RAMJT_population_conclusion"],
        "hardware_claims": {"confirmed": ["Retained caller copies six source bytes into local config+24 in ascending order.",
                                           "Retained public WCH default path uses FLASH_GetMACAddress(local6) then ascendingcfg.MacAddr copy."],
            "inference": ["Config offset/layout and call pattern are consistent with the saved WCH BLE reference candidate."],
            "unconfirmed": ["Physical MCU model/revision/PCB, identity values, uniqueness, factory provision, or BLE address validity.",
                            "Physical register semantics at1FFFF7E8/EC, resident ROM contents/ABI/version, RAM0/4/8 providers, and final OTA acceptance."]},
        "execution": {"new_original_or_canonical_read": False, "actual_identity_or_data_read": False, "compile": False,
                      "target_execute_emulate": False, "network": False, "hardware": False}}
    for name, obj in (("caller-evidence.json", caller), ("reference-evidence.json", reference)):
        out = OWN / name
        assert not out.exists()
        out.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "guards": len(caller["input_guards"]), "caller_source_ops": len(ops),
                      "native_HAL_records": len(native), "source_verifier_unchanged": True,
                      "copy_source": [8, 14], "copy_destination": [40, 46],
                      "outputs": [identity(OWN / n) for n in ("caller-evidence.json", "reference-evidence.json")]}))


if __name__ == "__main__":
    audit()
