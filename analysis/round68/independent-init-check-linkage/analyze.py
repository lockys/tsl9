"""R68 retained caller/alias guard analysis; no target or activation computation."""
import hashlib
import json
import re
import runpy
from pathlib import Path

BASE = Path("apk-analysis/tsl9-function-hardware")
PRIOR = BASE / "sixty-seventh-round"
OWN = BASE / "sixty-eighth-round/independent-init-check-linkage"
GUARDS = {}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    path = Path(path)
    data = path.read_bytes()
    row = {"path": path.as_posix(), "bytes": len(data), "sha256": digest(data)}
    GUARDS[row["path"]] = row
    return row


def load(path):
    identity(path)
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def audit():
    manifest_path = PRIOR / "model-root/export-manifest.json"
    manifest = load(manifest_path)
    assert identity(manifest_path)["sha256"] == "6ca340e97a1e0e6f15c56a46c5eb4a6d743178dfb0ce591c0688d24462691851"
    assert len(manifest["files"]) == 380 and manifest["source_model_inputs"] == 256
    root = manifest_path.parent / "experiments/tsl9-contract-model"
    source_path = root / "src/target_config_storage.c"
    source_id = identity(source_path)
    source = source_path.read_bytes()
    assert len(source) == 17664 and digest(source) == "360211857ed1f2babea5b64cb2e81882014053b2f02573dc32b8c48fef290117"
    assert source.endswith(b"\n")
    text = source.decode("utf-8-sig")
    identity(root / "src/target_config_storage.h")
    identity(root / "verify-target-config-storage-native.ps1")
    memory_ps = root / "verify-runtime-memory-layout.ps1"
    identity(memory_ps)
    binding_path = PRIOR / "model-root/evidence/round67-memory-native-binding.json"
    binding = load(binding_path)
    witness_path = PRIOR / "model-root" / binding["frozen_witness_file"]
    witness = load(witness_path)
    assert identity(witness_path)["sha256"] == binding["frozen_witness_sha256"]
    assert binding["current_native_profile_round"] == 67 and binding["preserved_frozen_native_sources"] == 53
    assert binding["unchanged_frozen_native_sources"] == 47 and len(binding["appended_native_sources"]) == 6
    frozen = []
    for record in binding["appended_native_sources"]:
        path = root / record["file"]
        ident = identity(path)
        data = path.read_bytes()
        count = record["frozen_prefix_bytes"]
        assert ident["sha256"] == record["current_sha256"]
        assert digest(data[:count]) == record["legacy_sha256"]
        assert len(data) - count == record["appended_bytes"] and digest(data[count:]) == record["appended_sha256"]
        assert next(r["sha256"] for r in witness["native_snapshot"] if r["file"] == record["file"]) == record["legacy_sha256"]
        frozen.append({"record": record, "current_source": ident, "prefix_and_complete_existing_suffix_verified": True})
    config_record = next(r for r in binding["appended_native_sources"] if r["file"] == "src/target_config_storage.c")
    assert config_record["frozen_prefix_bytes"] == 16980 and config_record["appended_bytes"] == 684
    assert config_record["legacy_sha256"] == "46b529fd470859d3f2f458384e3f653a9c4af0c2fb9316f8d5020b82c0da0ccb"
    assert "appended_native_sources.Count -ne 6" in memory_ps.read_text(encoding="utf-8-sig")
    ops = {int(pc, 16): {"instruction": insn, "line": text.count("\n", 0, m.start()) + 1}
           for m in re.finditer(r'"([^"\n]+) # original (?:0x)?([0-9a-f]+)\\n"', text)
           for insn, pc in [m.groups()]}
    expected = {0x9e2c: "addi sp, sp, -32", 0x9e2e: "sb zero, 177(gp)",
        0x9e34: ".insn cj 1, 1, tsl9_config_read_9d9e", 0x9e36: "sw a0, 8(sp)",
        0x9e38: "lbu a5, 9(sp)", 0x9e3c: "sw a1, 12(sp)", 0x9e40: "bne a4, a5, .Lconfig_9e2c_9e4e",
        0x9e4c: "beqz a5, .Lconfig_9e2c_9e5c", 0x9e5a: ".insn cj 1, 1, tsl9_config_persist_9d76",
        0x9e5c: "jal ra, tsl9_runtime_unported_935c", 0x9e60: "lw ra, 28(sp)", 0x9e62: "addi sp, sp, 32", 0x9e64: "ret",
        0x9d9e: "lui a5, 0x40", 0x9da2: "lw a5, 76(a5)", 0x9da4: "addi sp, sp, -32",
        0x9da6: "lui a1, 0x8078", 0x9daa: "sw ra, 28(sp)", 0x9dac: "mv a0, sp",
        0x9dae: "addi a1, a1, -1280", 0x9db2: "li a2, 8", 0x9db4: "jalr a5",
        0x9db6: "lw ra, 28(sp)", 0x9db8: "lw a0, 0(sp)", 0x9dba: "lw a1, 4(sp)",
        0x9dbc: "addi sp, sp, 32", 0x9dbe: "ret"}
    assert all(ops[pc]["instruction"] == instruction for pc, instruction in expected.items())
    captures = []
    for name, start, end, size, count in (("init-entry-code.json", 0x935c, 0x9388, 44, 17),
            ("init-value-code.json", 0x9312, 0x935c, 74, 31), ("identifier-code.json", 0x9298, 0x92d0, 56, 22),
            ("transform-code.json", 0x926e, 0x9298, 42, 17)):
        path = BASE / "sixty-eighth-round" / name
        capture = load(path)
        assert capture["passed"] and (capture["start"], capture["end_exclusive"], capture["bytes"], capture["instructions"]) == (start, end, size, count)
        assert not capture["actual_UID_or_data_or_ROM_or_other_body_read"]
        captures.append({"file": identity(path), "start": hex(start), "end_exclusive": hex(end), "bytes": size, "ops": count,
                         "parent_retained_code_hash_only": capture["raw_scope_sha256"]})
    for name in ("scope-admission.md", "check-chain-code-admission.md", "additional-code-admission.md"):
        identity(BASE / "sixty-eighth-round" / name)
    entry = load(BASE / "sixty-eighth-round/init-entry-code.json")
    raw_check = [{k: row[k] for k in ("addr", "size", "opcode")} for row in entry["rows"]]
    predicates = {r["addr"]: r["opcode"] for r in raw_check}
    assert predicates[0x9362] == "jal ra, 0x9d9e" and predicates[0x9368] == "lhu s0, 10(sp)"
    assert predicates[0x9374] == "sub a0, s0, a0" and predicates[0x937c] == "seqz a0, a0" and predicates[0x9380] == "sb a0, 175(gp)"
    helper = BASE / "sixty-sixth-round/independent-readonly-layout/analyze.py"
    identity(helper)
    metadata = runpy.run_path(str(helper), run_name="metadata_only")["elf_metadata"]
    natives = []
    for language in ("c", "cpp"):
        rp = PRIOR / f"platform-{language}.json"
        j = load(rp)
        aggregate_id = identity(j["object"])
        assert aggregate_id["sha256"] == j["object_sha256"] and aggregate_id["bytes"] == j["object_bytes"]
        meta = metadata(j["object"])
        symbols = {r["name"]: r for r in meta["symbols"]}
        read = symbols["tsl9_config_read_9d9e"]
        assert (read["type"], read["binding"], read["size"]) == (2, 0, 34) and read["section"]
        assert "tsl9_internal_config_read_9d9e" not in symbols
        assert symbols["tsl9_runtime_unported_935c"]["section"] == 0
        references = [r for r in meta["relocations"] if r["symbol"] == "tsl9_runtime_unported_935c"]
        assert len(references) == 1 and references[0]["offset"] == 48 and references[0]["type"] == 17
        config = next(r for r in j["config_bodies"] if r["original_va"] == 0x9e2c)
        reader = next(r for r in j["config_bodies"] if r["original_va"] == 0x9d9e)
        assert config["expected_bytes"] == config["actual_bytes"] == 58
        assert reader["expected_bytes"] == reader["actual_bytes"] == 34
        assert reader["compiled_normalized_sha256"] == reader["original_normalized_sha256"] == "a82d722d2d9a4e4ce5ef4860545790074e01a36f5b6696859d3615ea3b3373d6"
        assert config["compiled_normalized_sha256"] == config["original_normalized_sha256"] == "9ea89d25e9ff68e6e4b35a20f4d546767cfa804ab302d353057d06ba7a290736"
        assert sum(r["original_target"] == 0x935c and r["offset"] == 48 and r["bytes"] == 4 for r in config["symbolic_jumps"]) == 1
        natives.append({"language": language, "receipt": identity(rp), "aggregate": aggregate_id,
            "existing_private_read": read, "caller_body": config, "reader_body": reader, "935C_reference": references[0],
            "alias_not_yet_present": True, "strong_hidden_alias_expected": {"binding": 1, "visibility": 2, "type": 2, "size": 34,
                "section_value_size_must_equal": "tsl9_config_read_9d9e", "additional_code_bytes": 0}})
    alias_append = """\n/* R68: hidden alias for the existing config reader; no duplicate body. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_internal_config_read_9d9e(void)
    __attribute__((alias("tsl9_config_read_9d9e"), visibility("hidden"), used));
#ifdef __cplusplus
}
#endif
""".encode("ascii")
    proposed = source + alias_append
    transition = {"kind": "R68-proposed-alias-only-source-guard-transition", "proposal_not_applied": True,
        "source": source_id, "existing_frozen_record": config_record, "all_six_existing_container_guards": frozen,
        "minimal_append_text": alias_append.decode("ascii"), "append_bytes": len(alias_append), "append_sha256": digest(alias_append),
        "example_new_full_bytes": len(proposed), "example_new_full_sha256": digest(proposed),
        "record_update_obligations": {"legacy_sha256": config_record["legacy_sha256"], "frozen_prefix_bytes": 16980,
            "current_sha256_example": digest(proposed), "appended_bytes_example": len(proposed) - 16980,
            "appended_sha256_example_entire_suffix": digest(proposed[16980:]),
            "current_transition": {"prior_round": 67, "prior_full_source_bytes": 17664, "prior_full_source_sha256": source_id["sha256"],
                "prior_full_source_file_obligation": "exact retained R67 source/prior-product copy, not edited current source",
                "append_bytes_example": len(alias_append), "append_sha256_example": digest(alias_append)},
            "native_snapshot_current_source_sha256_must_change": True, "appended_containers_stay": 6,
            "unchanged_frozen_sources_stay": 47, "preserved_frozen_sources_stay": 53,
            "frozen_fixture_and_witness_must_remain_unchanged": True},
        "limits": ["Example suffix hash only applies to the exact displayed text. Parent may choose different appended comment, then must compute actual byte/hash guards.",
                   "Preserve every byte of completeR67 source17664, not merely original16980. Keep existing684 alias suffix and historical comments.",
                   "New alias must be strongGLOBAL/HIDDEN/FUNC with exact same section/value/size34; no wrapper or second body.",
                   "Existing header and9E2C body need no ABI/source change. New unit can use externC register-entry symbol declaration.",
                   "Alias prototype is a name/register-entry carrier; a0/a1 two-word result is not a portable host C aggregate ABI."]}
    evidence = {"kind": "R68-retained-init-check-caller-alias-evidence", "baseline": {
        "round": 67, "members": 380, "model_inputs": 256, "manifest": identity(manifest_path),
        "verification_parent_supplied": "8c35dc843ed1f299f266c4ab512c7f673117ad30b7edd72301c6b539ab176919", "destination_rehashed": False},
        "native_evidence": natives, "selected_existing_source_operands": [{"pc": hex(pc), **ops[pc]} for pc in sorted(expected)],
        "config_read_contract": {"original_range": ["0x9d9e", "0x9dc0"], "bytes": 34, "ops": 14, "frame_bytes": 32,
            "ROM_slot_numeric": "0x4004c", "fresh_pointer_load_pc": "0x9da2", "indirect_call_pc": "0x9db4",
            "call_operands": {"a0": "current_sp", "a1": "0x08077b00", "a2": 8},
            "return": {"a0": "LW current_sp+0", "a1": "LW current_sp+4", "ra": "restored fromsp+28", "sp": "restored+32"},
            "provider_limit": "Numeric count8 is not proof of bytes/words/copy completion or Flash mapping validity. No contents at08077B00 were read."},
        "caller_9E2C": {"bytes": 58, "frame_bytes": 32, "initial_store": "SB zero GP+177 at9E2E",
            "config_read_call": "9E34 2B C.JAL toexisting private9D9E", "conditional_normalization_persist": "existing path retained",
            "check_call": "9E5C 4B JAL17 to935C fromboth normalization paths, conditional on prior callees returning",
            "source_changes_required": False},
        "admitted_code_guards": captures, "935C_comparison_operands": raw_check,
        "935C_raw_predicate": {"saved_field": "LHU sp+10 initially snapshots upper16 of configRead firstword into s0; after9312 the predicate uses zeroextend16(s0). Preservation by9312 is a separate callee obligation.",
            "rhs": "FULL32 a0 returned by9312; no implicit16-bit truncation",
            "formula": "flag = (((zeroextend16(s0_after9312) - returned_a0_u32) modulo2^32) ==0) ?1:0",
            "store": "SB flag toGP+175 at9380; also returns0/1 ina0", "GP175_and_GP177_are_different_bytes": True,
            "no_constant_true_or_success_provider": True},
        "scope_limits": ["Only4captured executable scopes were guarded; gap92D0..9312 was neither opened nor filled.",
            "Other3captured bodies are identity/hash/code-scope metadata only here; no host implementation/activation/provisioning generator is produced.",
            "ROM4004C raw count8/6 semantics, actual identity/license/data contents, physicalMCU/ROM/auth validity/runtime remain unproved.",
            "Alloriginal comparisons, flag stores, callers, provider calls and failure behavior must remain unchanged.",
            "Proposed alias and guard transition are not actualR68 native/compiler evidence."],
        "execution": {"raw_BIN_or_canonical_read": False, "new_original_data_or_ROM_read": False,
            "actual_identity_license_data_read_or_activation_generated": False, "compile_or_link": False,
            "target_execute_emulate": False, "network": False, "hardware": False},
        "input_guards": sorted(GUARDS.values(), key=lambda r: r["path"])}
    for name, obj in (("linkage-evidence.json", evidence), ("guard-transition.json", transition)):
        out = OWN / name
        assert not out.exists()
        out.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "guards": len(evidence["input_guards"]), "old_full_prefix_bytes": 17664,
                      "alias_example_append_bytes": len(alias_append), "native_reader_bytes": 34,
                      "outputs": [identity(OWN / name) for name in ("linkage-evidence.json", "guard-transition.json")]}))


if __name__ == "__main__":
    audit()
