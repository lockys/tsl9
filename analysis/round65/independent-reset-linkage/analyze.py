"""R65: original reset roles from retained reports; current ELF metadata only."""
import hashlib
import json
import re
import runpy
from collections import Counter
from pathlib import Path

BASE = Path("apk-analysis/tsl9-function-hardware")
PRIOR = BASE / "sixty-fourth-round"
OWN = BASE / "sixty-fifth-round/independent-reset-linkage"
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
    helper = PRIOR / "independent-startup-frontier/analyze.py"
    identity(helper)
    metadata = runpy.run_path(str(helper), run_name="retained_metadata_reader")["elf_metadata"]
    retained = BASE / "fifty-first-round/independent-runtime-memory/static-evidence.json"
    old = load(retained)
    body = [{k: r[k] for k in ("addr", "size", "opcode", "type")} for r in old["body"]]
    assert len(body) == 40 and sum(r["size"] for r in body) == 148
    assert body[0]["addr"] == 0x183fe and body[-1]["addr"] + body[-1]["size"] == 0x18492
    by_pc = {r["addr"]: r for r in body}
    assert by_pc[0x1841a]["opcode"] == "addi a2, gp, 136"
    assert by_pc[0x18432]["opcode"] == "addi a0, gp, 136"
    assert [(r["addr"], r["size"], r["opcode"]) for r in body[-3:]] == [
        (0x18488, 4, "mret"), (0x1848c, 4, "mret"), (0x18490, 2, "j 0x18490")]
    proposed_pairs = [
        (0, "gp", "__tsl9_data_start", 0x20004000),
        (8, "sp", "__tsl9_stack_top", 0x20010000),
        (16, "data_load", "__tsl9_data_load", 0x1a7e0),
        (56, "bss_end", "__tsl9_bss_end", 0x2000c950),
        (102, "vector", "__tsl9_vector_table", 0x8038),
        (122, "runtime_entry", "__tsl9_runtime_entry", 0x8fe6),
    ]
    existing_pairs = {int(r["site"], 0) - 0x183fe: r for r in old["PC_relative_arithmetic"]}
    pairs = []
    for offset, role, symbol, target in proposed_pairs:
        row = existing_pairs[offset]
        assert row["role"] == role and int(row["address"], 0) == target
        pairs.append({"offset": offset, "hi_pc": hex(0x183fe + offset), "lo_pc": hex(0x18402 + offset),
                      "role": role, "symbol": symbol, "numeric_original_target": hex(target),
                      "relocations": [23, 24], "low_anchor": "the exact corresponding AUIPC location",
                      "basis": "retained R51 PC_relative_arithmetic, not new raw/canonical reads"})
    assert set(existing_pairs) == {0, 8, 16, 56, 102, 122}
    proposed_direct = [{"offset": 118, "site": "0x18474", "symbol": "sc_native_init", "target": "0x1849e", "rd": 1, "bytes": 4, "relocation": 17},
                       {"offset": 134, "site": "0x18484", "symbol": "__tsl9_rom_entry", "target": "0x40000", "rd": 0, "bytes": 4, "relocation": 17}]
    assert [(r["site"], r["target"], r["rd"]) for r in old["direct_edges"]] == [(r["site"], r["target"], r["rd"]) for r in proposed_direct]
    baseline = load(PRIOR / "product-copy.json")
    readback = load(PRIOR / "destination-readback-audit.json")
    assert baseline["passed"] and readback["passed"]
    assert baseline["product_files"] == readback["product_files"] == 361
    assert baseline["source_model_inputs"] == readback["source_model_inputs"] == 246
    assert baseline["manifest_sha256"] == readback["product_manifest_sha256"] == "7854044b990b2b20e093d787159a1235bc794309f2ec1e1279f96b70efabfb9e"
    selected_sources, language_rows = {}, []
    for language in ("c", "cpp"):
        receipt_path = PRIOR / f"platform-{language}.json"
        receipt = load(receipt_path)
        aggregate_id = identity(receipt["object"])
        assert aggregate_id["sha256"] == receipt["object_sha256"] and aggregate_id["bytes"] == receipt["object_bytes"]
        aggregate = metadata(receipt["object"])
        actual_und = {s["name"] for s in aggregate["symbols"] if s["name"] and s["section"] == 0}
        assert actual_und == set(receipt["undefined_symbols"]) and len(actual_und) == 222
        symbols = {s["name"]: s for s in aggregate["symbols"]}
        selected_names = ("tsl9_image_entry", "tsl9_reset_entry", "sc_native_init", "__tsl9_vector_table", "__tsl9_runtime_entry",
                          "tsl9_default_irq_1848c", "tsl9_default_irq_18490")
        for name in selected_names:
            assert symbols[name]["section"] != 0
        assert symbols["tsl9_reset_entry"]["size"] == 154 and symbols["sc_native_init"]["size"] == 234
        assert symbols["tsl9_default_irq_1848c"]["size"] == 4 and symbols["tsl9_default_irq_18490"]["size"] == 2
        assert not [s for s in aggregate["symbols"] if "18488" in s["name"]]
        components, incoming = [], []
        for component in receipt["components"]:
            ident = identity(component["object"])
            assert ident["sha256"] == component["object_sha256"] and ident["bytes"] == component["object_bytes"]
            meta = metadata(component["object"])
            source = next((Path(s).name for s in meta["file_symbols"] if s.endswith(".c")), Path(component["object"]).stem.rsplit("-", 1)[0] + ".c")
            for reloc in meta["relocations"]:
                if reloc["symbol"] in ("tsl9_reset_entry", "sc_native_init"):
                    incoming.append({"source": source, **reloc})
            if source in ("target_reset.c", "target_system_clock.c", "target_vectors.c"):
                components.append({"source": source, "identity": ident, "relocations": meta["relocations"],
                                   "selected_symbols": [s for s in meta["symbols"] if s["name"] in selected_names]})
        assert len(receipt["components"]) == 32 and len(components) == 3 and len(incoming) == 2
        assert any(r["source"] == "target_vectors.c" and r["symbol"] == "tsl9_reset_entry" and r["type"] == 17 and r["offset"] == 0 for r in incoming)
        assert any(r["source"] == "target_reset.c" and r["symbol"] == "sc_native_init" and r["type"] == 19 and r["offset"] == 120 for r in incoming)
        reset = next(c for c in components if c["source"] == "target_reset.c")
        assert len(reset["relocations"]) == 16
        assert Counter(r["type"] for r in reset["relocations"]) == {23: 7, 24: 7, 19: 1, 17: 1}
        removed_uses = [r for r in aggregate["relocations"] if r["symbol"] in ("__tsl9_data_end", "__tsl9_bss_start")]
        assert len(removed_uses) == 2 and all(r["section"] == ".text.tsl9_reset" and r["type"] == 23 for r in removed_uses)
        assert "__tsl9_stack_top" not in symbols
        proposed_und = (actual_und - {"__tsl9_data_end", "__tsl9_bss_start"}) | {"__tsl9_stack_top"}
        assert len(proposed_und) == 221
        slots = receipt["vector_slots"]
        assert [(slots[i]["word"], slots[i]["original_target"], slots[i]["symbol"]) for i in (0, 2, 3)] == [
            (0, 0x8000, "tsl9_image_entry"), (2, 0x1848c, "tsl9_default_irq_1848c"), (3, 0x18490, "tsl9_default_irq_18490")]
        suffix = [{k: row[k] for k in ("symbol", "original_va", "bytes", "exact_original_bytes", "section")}
                  for row in receipt["default_bodies"] if row["original_va"] in (0x18488, 0x1848c, 0x18490)]
        assert len(suffix) == 2
        for path, expected in receipt["source_sha256"].items():
            if Path(path).name not in ("target_reset.c", "target_vectors.c", "target_system_clock.c"):
                continue
            ident = identity(path)
            assert ident["sha256"] == expected
            selected_sources[Path(path).name] = ident
        language_rows.append({"language": language, "aggregate": aggregate_id,
                              "selected_symbols": [symbols[name] for name in selected_names],
                              "components": components, "incoming_from_all_32_components": incoming,
                              "aggregate_reset_clock_bindings": [r for r in aggregate["relocations"] if r["symbol"] in ("tsl9_reset_entry", "sc_native_init")],
                              "removed_symbol_native_uses": removed_uses, "existing_suffix_bodies": suffix,
                              "vector_slots_0_2_3": [slots[i] for i in (0, 2, 3)],
                              "actual_aggregate_UND": 222, "proposed_aggregate_UND": 221})
    src_root = Path(selected_sources["target_reset.c"]["path"]).parent
    for name in ("target_reset.h", "runtime_memory_layout.c", "runtime_memory_layout.h", "target_system_clock.h"):
        selected_sources[name] = identity(src_root / name)
    source = (src_root / "target_reset.c").read_text(encoding="utf-8-sig")
    for fragment in ('"li gp,0x20004000', '"li sp,0x20010000', '"la a2,__tsl9_data_end',
                     '"la a0,__tsl9_bss_start', '"call sc_native_init', '"j __tsl9_rom_entry'):
        assert fragment in source
    rml = (src_root / "runtime_memory_layout.c").read_text(encoding="utf-8-sig")
    required_rml = ["v.gp=pair(p,reset,0u);v.sp=pair(p,reset,8u)", "v.data_start=v.gp", "word(p+28)",
                    "word(p+52)", "pair(p,reset,56u)", "pair(p,reset,102u)", "jump(p,reset,118u)",
                    "pair(p,reset,122u)", "jump(p,reset,134u)", "n!=148u"]
    assert all(fragment in rml for fragment in required_rml)
    identity(BASE / "fifty-first-round/independent-runtime-memory/contract.md")
    identity(BASE / "fifty-sixth-round/native-target-status.md")
    proposal_und = ["__tsl9_data_start", "__tsl9_stack_top", "__tsl9_data_load", "__tsl9_bss_end", "__tsl9_rom_entry"]
    contract = {"kind": "R65-retained-original-reset-symbolic-contract", "baseline_product_copy_receipt": baseline,
        "retained_original_evidence": identity(retained), "original_reset": {"start": "0x183fe", "end_exclusive": "0x18492", "bytes": 148, "instructions": 40},
        "body_partition": [
            {"start": "0x183fe", "end_exclusive": "0x18488", "bytes": 138, "instructions": 37, "role": "main prefix ending JALx0 ROM transfer"},
            {"start": "0x18488", "end_exclusive": "0x1848c", "bytes": 4, "instructions": 1, "role": "internal observed MRET word; no existing native symbol"},
            {"start": "0x1848c", "end_exclusive": "0x18490", "bytes": 4, "instructions": 1, "role": "reuse existing vector word2 default MRET"},
            {"start": "0x18490", "end_exclusive": "0x18492", "bytes": 2, "instructions": 1, "role": "reuse existing vector word3 self-loop"}],
        "partition_limit": "Main/internal split is a reconstruction representation, not proof of original ABI function symbols or dynamic suffix reachability.",
        "proposed_PC_pairs": pairs, "proposed_direct_edges": proposed_direct,
        "nonrelocated_boundary_operands": [
            {"offset": 24, "pc": "0x18416", "opcode": "mv a1, gp", "role": "data_start equals GP"},
            {"offset": 28, "pc": "0x1841a", "opcode": "addi a2, gp, 136", "role": "data_end; no PC pair or independent native symbol"},
            {"offset": 52, "pc": "0x18432", "opcode": "addi a0, gp, 136", "role": "bss_start; no PC pair or independent native symbol"}],
        "proposed_reset_summary": {"main_bytes": 138, "separate_internal_MRET_bytes": 4, "component_code_bytes": 142,
            "PC_pairs": 6, "HI23": 6, "LO24": 6, "JAL17": 2, "relocations": 14,
            "true_undefined_symbols": proposal_und, "true_undefined_count": 5,
            "defined_other_component_targets": ["sc_native_init", "__tsl9_vector_table", "__tsl9_runtime_entry"],
            "removed_native_symbols": ["__tsl9_data_end", "__tsl9_bss_start"], "new_symbol": "__tsl9_stack_top"},
        "layout_obligations": old["layout"], "copy_loop": old["copy_loop"], "zero_loop": old["zero_loop"], "CSR": old["CSR"],
        "retained_RML_source_requirements": required_rml,
        "binding_limits": ["Linker must explicitly provide original GP/data_start and stack_top values; no RAM allocation or stack capacity inferred.",
            "data_end and bss_start remain distinct numeric role obligations, both GP+136, even without native UND relocations.",
            "Six LO12_I relocations must name their own corresponding AUIPC anchors; addends0 do not excuse register/opcode/width mismatches.",
            "Clock uses original4B JAL rd1 at118, not current8B CALL_PLT expansion; ROM remains4B JAL rd0 at134.",
            "Existing vector defaults1848C/18490 must not be copied into the reset component again.",
            "RML requires148 contiguous bytes; ET_REL sections do not prove final138+4+4+2 placement or physical startup.",
            "Physical resident ROM callability, MRET behavior, IRQ mode, data contents and final image acceptance remain unknown."],
        "source_guards": selected_sources, "all_input_guards": sorted(GUARDS.values(), key=lambda r: r["path"]),
        "execution": {"raw_BIN_read": False, "canonical_read": False, "new_original_code_or_data_read": False,
                      "compile": False, "target_execute_emulate": False, "network": False, "hardware": False}}
    bindings = {"kind": "R65-actual-R64-C-Cpp-reset-linkage-metadata", "languages": language_rows,
                "summary": {"same_C_CPP_aggregate_SHA": language_rows[0]["aggregate"]["sha256"] == language_rows[1]["aggregate"]["sha256"],
                    "actual_reset_bytes": 154, "actual_reset_component_bytes": 1756, "actual_reset_relocations": 16,
                    "actual_aggregate_UND": 222, "proposed_aggregate_UND": 221,
                    "duplicate_existing_suffix_symbols": False, "proposed_R65_target_compiled_or_verified_by_this_worker": False},
                "limits": "Metadata/source proof for current R64 only. Proposed R65 byte equality/relocation existence still requires independent actual artifact checks by parent."}
    for name, obj in (("reset-evidence.json", contract), ("linkage-evidence.json", bindings)):
        out = OWN / name
        assert not out.exists()
        out.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"input_guards": len(contract["all_input_guards"]), "outputs": [identity(OWN / n) for n in ("reset-evidence.json", "linkage-evidence.json")],
                      "proposed_pairs": 6, "proposed_relocations": 14, "proposed_reset_UND": 5,
                      "proposed_aggregate_UND": 221, "passed": True}))


if __name__ == "__main__":
    audit()
