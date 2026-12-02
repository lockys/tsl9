"""Bounded static Xwchc encoding-profile check; never assembles or executes target code."""
import argparse
import hashlib
import itertools
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE = "conditional-LLVM-Xwchc-RVInst16CL-GPRC"
PINS = {
    "RISCVInstrInfoXwch.td": {
        "sha256": "d18a5c4d0722e20d3d0398f180931118a5125c9ada56a64d32c602ad5bd71490",
        "git_blob_sha1": "6a40511deb0a8964b16dc06af61575d7cf48b9b6"},
    "xwchc-valid.s": {
        "sha256": "d4b64865497e1ecb8a8e3089c5bdc961b54cdedcdb8c3116bf679c70df683b32",
        "git_blob_sha1": "da0a3e44840bfc80efc7e0ee43e73e942a7ca155"},
    "../instruction-format-reference/RISCVInstrFormatsC.td": {
        "sha256": "35bd917d2c72ddc96e5d6d1677af94479168e20d0bf1094bd4f02f9ef1ae578c",
        "git_blob_sha1": "4f0bcf4359b39771fbeea7146f78f288a2baf7c1"},
    "../instruction-format-reference/RISCVRegisterInfo.td": {
        "sha256": "407eb7bbeae09bb83edbd3d274dadba65e7f066624375672a58b6317d4ba43e2",
        "git_blob_sha1": "e8b7ee8a91f731e88bc7802faccafaa5cdd04e0a"}}


def sha(value):
    return hashlib.sha256(value).hexdigest()


def serialized(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def decode_lbu(raw, profile):
    if profile != PROFILE:
        raise ValueError("Xwchc profile must be selected explicitly")
    if type(raw) is not int or not 0 <= raw <= 0xFFFF:
        raise ValueError("expected one uint16 instruction value")
    if raw & 0xE003 != 0x2000:
        raise ValueError("not QK_C_LBU in this selected profile")
    return {"mnemonic": "qk.c.lbu", "rd": 8 + ((raw >> 2) & 7),
            "rs1": 8 + ((raw >> 7) & 7),
            "imm": ((raw >> 12) & 1) | (((raw >> 5) & 3) << 1)
                   | (((raw >> 10) & 3) << 3)}


def encode_lbu(rd, rs1, imm):
    if not 8 <= rd <= 15 or not 8 <= rs1 <= 15 or not 0 <= imm <= 31:
        raise ValueError("operand outside selected compact-register profile")
    return (0x2000 | ((rd - 8) << 2) | ((rs1 - 8) << 7)
            | ((imm & 1) << 12) | (((imm >> 1) & 3) << 5)
            | (((imm >> 3) & 3) << 10))


def is_target(raw):
    try:
        decoded = decode_lbu(raw, PROFILE)
    except ValueError:
        return False
    return decoded == {"mnemonic": "qk.c.lbu", "rd": 13, "rs1": 13, "imm": 0}


def derive():
    sources = {}
    texts = {}
    for name, pin in PINS.items():
        raw = (HERE / name).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        assert sha(raw) == pin["sha256"] and blob == pin["git_blob_sha1"], "source identity: " + name
        sources[name] = {**pin, "bytes": len(raw),
                         "source_blob_url": "https://api.github.com/repos/llvm/llvm-project/git/blobs/" + blob}
        texts[name] = raw.decode("utf-8")
    download_bytes = (HERE / "download.json").read_bytes()
    download = json.loads(download_bytes)
    assert download["sha256"] == PINS["RISCVInstrInfoXwch.td"]["sha256"]
    assert download["git_blob_sha1"] == PINS["RISCVInstrInfoXwch.td"]["git_blob_sha1"]
    assert download["bytes"] == sources["RISCVInstrInfoXwch.td"]["bytes"]
    format_download_bytes = (HERE.parent / "instruction-format-reference/download.json").read_bytes()
    format_download = json.loads(format_download_bytes)
    for row in format_download["files"]:
        name = "../instruction-format-reference/" + row["name"]
        assert row["sha256"] == PINS[name]["sha256"] and row["git_blob_sha1"] == PINS[name]["git_blob_sha1"]
        assert row["bytes"] == sources[name]["bytes"]
    assert len(format_download["files"]) == 2
    td = texts["RISCVInstrInfoXwch.td"]
    evidence = [
        (41, 'let Predicates = [HasVendorXwchc], DecoderNamespace = "Xwchc" in {'),
        (43, "let hasSideEffects = 0, mayLoad = 1, mayStore = 0 in"),
        (44, "def QK_C_LBU : RVInst16CL<0b001, OPC_C0, (outs GPRC:$rd),"),
        (45, "(ins BasePtrC:$rs1, uimm5_optional:$imm),"),
        (46, '"qk.c.lbu", "$rd, ${imm}(${rs1})">,'),
        (48, "bits<5> imm;"), (49, "let Inst{12} = imm{0};"),
        (50, "let Inst{11-10} = imm{4-3};"), (51, "let Inst{6-5} = imm{2-1};"),
        (132, "def : CompressPat<(LBU GPRC:$rd, BasePtrC:$rs1, uimm5:$imm),"),
        (133, "(QK_C_LBU GPRC:$rd, BasePtrC:$rs1, uimm5:$imm)>;")]
    td_lines = td.splitlines()
    for line, expected in evidence:
        assert td_lines[line - 1].strip() == expected, f"TableGen field at line {line}"
    format_name = "../instruction-format-reference/RISCVInstrFormatsC.td"
    register_name = "../instruction-format-reference/RISCVRegisterInfo.td"
    inherited_evidence = [
        (format_name, 18, 'def OPC_C0 : RISCVCOpcode<"C0", 0b00>;'),
        (format_name, 87, "class RVInst16CL<bits<3> funct3, RISCVCOpcode opcode, dag outs, dag ins,"),
        (format_name, 90, "bits<3> rd;"), (format_name, 91, "bits<3> rs1;"),
        (format_name, 93, "let Inst{15-13} = funct3;"),
        (format_name, 94, "let Inst{9-7} = rs1;"), (format_name, 95, "let Inst{4-2} = rd;"),
        (format_name, 96, "let Inst{1-0} = opcode.Value;"),
        (register_name, 22, "let HWEncoding{4-0} = Enc;"),
        (register_name, 198, 'def X8  : RISCVRegWithSubRegs<8, "x8", [X8_W], ["s0", "fp"]>, DwarfRegNum<[8]>;'),
        (register_name, 203, 'def X13 : RISCVRegWithSubRegs<13,"x13", [X13_W], ["a3"]>, DwarfRegNum<[13]>;'),
        (register_name, 381, 'def GPRC : GPRRegisterClass<(add (sequence "X%u", 10, 15),'),
        (register_name, 382, '(sequence "X%u", 8, 9))> {'),
        (register_name, 383, 'let DecoderMethod = "DecodeSimpleRegisterClass<RISCV::X8, 8>";'),
        (register_name, 384, 'let DiagnosticString = "register must be a GPR from x8 to x15";')]
    for file, line, expected in inherited_evidence:
        assert texts[file].splitlines()[line - 1].strip() == expected, f"inherited field: {file}:{line}"
    # Read only CHECK comments. The assembly input is neither executed nor assembled.
    vectors = []
    lines = texts["xwchc-valid.s"].splitlines()
    for i, line in enumerate(lines):
        match = re.fullmatch(r"# CHECK-ASM-AND-OBJ: qk\.c\.lbu (s0), (\d+)\((s0)\)", line)
        if not match:
            continue
        encoding = re.fullmatch(r"# CHECK-ASM: encoding: \[0x([0-9a-f]{2}),0x([0-9a-f]{2})\]", lines[i + 1])
        assert encoding, "missing adjacent official encoding vector"
        raw_bytes = bytes(int(x, 16) for x in encoding.groups())
        word = int.from_bytes(raw_bytes, "little")
        imm = int(match[2])
        assert decode_lbu(word, PROFILE) == {"mnemonic": "qk.c.lbu", "rd": 8, "rs1": 8, "imm": imm}
        assert encode_lbu(8, 8, imm) == word
        vectors.append({"assertion_line": i + 1, "encoding_line": i + 2,
                        "input_line": i + 3, "bytes_LE_hex": raw_bytes.hex(), "word": word,
                        "rd": 8, "rs1": 8, "imm": imm})
    assert [v["imm"] for v in vectors] == [0, 0, 1, 2, 4, 8, 16]
    assert all("+xwchc" in lines[i] for i in (0, 2, 3))
    target = decode_lbu(0x2294, PROFILE)
    assert is_target(0x2294) and encode_lbu(13, 13, 0) == 0x2294
    mutations = []
    for bit in range(16):
        raw = 0x2294 ^ (1 << bit)
        assert not is_target(raw), "target operand mutation not distinguished"
        try:
            decoded = decode_lbu(raw, PROFILE)
            reason = "valid_LBU_different_operand"
        except ValueError:
            decoded = None
            reason = "different_opcode"
        mutations.append({"flipped_bit": bit, "word": raw, "target_match": False,
                          "classification": reason, "decoded": decoded})
    invalid_inputs = [-1, 65536, 0.0, "0x2294", True]
    for raw in invalid_inputs:
        try:
            decode_lbu(raw, PROFILE)
        except ValueError:
            continue
        raise AssertionError("invalid input accepted")
    for profile in (None, "", "RV32C", "Xwchc-is-not-selected"):
        try:
            decode_lbu(0x2294, profile)
        except ValueError:
            continue
        raise AssertionError("profile precondition bypass")
    words = set()
    for rd, rs1, imm in itertools.product(range(8, 16), range(8, 16), range(32)):
        word = encode_lbu(rd, rs1, imm)
        assert decode_lbu(word, PROFILE) == {"mnemonic": "qk.c.lbu", "rd": rd, "rs1": rs1, "imm": imm}
        words.add(word)
    assert len(words) == 2048
    return {
        "schema": "LLVM-Xwchc-conditional-LBU-profile-v1", "passed": True, "blocking_findings": [],
        "source_files": sources, "download_json_sha256": sha(download_bytes),
        "format_download_json_sha256": sha(format_download_bytes),
        "TableGen_evidence": [{"line": line, "text": text} for line, text in evidence],
        "inherited_format_evidence": [{"file": file, "line": line, "text": text}
                                      for file, line, text in inherited_evidence],
        "official_LBU_vectors": vectors,
        "target": {"raw_uint16": 0x2294, "bytes_LE_hex": "9422", "selected_profile": PROFILE,
                   "decoded": target, "text": "qk.c.lbu a3, 0(a3)",
                   "fields": {"funct3_bits15_13": 1, "quadrant_bits1_0": 0,
                              "rd_compact_bits4_2": 5, "rs1_compact_bits9_7": 5,
                              "imm_bit12_to_bit0": 0, "imm_bits11_10_to_bits4_3": 0,
                              "imm_bits6_5_to_bits2_1": 0}},
        "source_confirmed_inherited_format": {
            "RVInst16CL_funct3": "bits15:13", "OPC_C0": "bits1:0 = 00",
            "RVInst16CL_rd": "bits4:2 compact index", "RVInst16CL_rs1": "bits9:7 compact index",
            "GPRC_mapping": "compact index i denotes x(8+i); x13 ABI alias a3",
            "base_format_and_register_definition_locally_verified": True,
            "GPRC_declaration_order_used_as_encoding": False,
            "GPRC_decoder_anchor": "DecodeSimpleRegisterClass<RISCV::X8, 8>",
            "nonzero_register_indices_directly_tested_by_official_LBU_vectors": False,
            "all_official_LBU_vectors_use": "s0/x8, s0/x8"},
        "host_checks": {"official_vectors": len(vectors), "all_operand_combinations": len(words),
                        "single_bit_target_negatives": mutations, "invalid_input_cases_rejected": len(invalid_inputs),
                        "missing_or_other_profile_cases_rejected": 4},
        "limits": {"ISA_selection_conditional": True, "TSL9_hardware_ISA_proved": False,
                   "resident_executed": False, "assembly_test_executed_or_assembled": False,
                   "SDK_or_target_ABI_proved": False, "native_or_D_modified": False,
                   "new_network_requests": 0}}


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = serialized(derive())
    if args.write:
        assert not (HERE / "final-audit.json").exists(), "sealed scope"
        with (HERE / "report.json").open("xb") as handle:
            handle.write(report)
    else:
        assert (HERE / "report.json").read_bytes() == report, "byte-exact report mismatch"
        seal_path = HERE / "final-audit.json"
        if seal_path.exists():
            seal = json.loads(seal_path.read_bytes())
            assert seal["passed"] and seal["sealed"] and seal["review_sha256"] == sha(report)
            for row in seal["members"]:
                assert Path(row["path"]).name == row["path"]
                data = (HERE / row["path"]).read_bytes()
                assert len(data) == row["bytes"] and sha(data) == row["sha256"], row["path"]
    print(json.dumps({"passed": True, "mode": "write" if args.write else "check",
                      "official_LBU_vectors": 7, "operand_combinations": 2048,
                      "target_single_bit_negatives": 16, "target": "qk.c.lbu a3, 0(a3)",
                      "ISA_selection_conditional": True,
                      "inherited_format_and_register_sources_verified": True}, indent=2))


if __name__ == "__main__":
    main()
