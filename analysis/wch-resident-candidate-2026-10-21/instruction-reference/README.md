# Conditional LLVM Xwchc instruction profile

The retained public LLVM source blobs support the following **conditional** decode:

```text
uint16 0x2294 / little-endian bytes 94 22
Xwchc selected: qk.c.lbu a3, 0(a3)
```

This is a source-bound encoding/profile result. It does not prove the ISA enabled on a physical TSL9, the resident's identity, target execution behavior, or an ABI. No target instruction or assembly test was executed or assembled. No native provider or D file was changed.

`report.json` pins the actual SHA-256 and Git blob SHA-1 of four local public source files. The two original files and `download.json` are preserved without changes. The supplementary files remain in sibling `../instruction-format-reference/`; the checker reads them without copying or modifying them. Each blob identity is independently checked as `SHA1("blob " + decimal_size + NUL + original_bytes)`. The sources are individual content-addressed references; this does not assert a common compiler build or release revision.

| Source | Exact evidence |
| --- | --- |
| `RISCVInstrInfoXwch.td` | Line 41 gates the definitions on `HasVendorXwchc`; 44–51 select `RVInst16CL`, funct3 `001`, `OPC_C0`, compact registers and the unsigned 5-bit immediate. Bits 12, 11:10 and 6:5 hold immediate bits 0, 4:3 and 2:1. Lines 132–133 map standard LBU compression to this instruction. |
| `../instruction-format-reference/RISCVInstrFormatsC.td` | Line 18 makes `OPC_C0=00`; 87–96 define funct3 at 15:13, rs1 at 9:7, rd at 4:2 and opcode at 1:0. |
| `../instruction-format-reference/RISCVRegisterInfo.td` | Lines 381–384 admit x8..x15 and select decoder anchor `DecodeSimpleRegisterClass<RISCV::X8, 8>`; line 203 gives x13 its `a3` alias. Register-class allocation order is not used as the encoded register index. |
| `xwchc-valid.s` | Lines 7–27 provide seven LBU expected encodings: two zero-offset cases, then offsets 1/2/4/8/16; all use s0/x8 for both registers. Its RUN comments explicitly select `+xwchc`. |

For `0x2294`, funct3=1 and quadrant=0; rd and rs1 compact indices are each 5, hence each maps to x13/a3. Every immediate field is zero. The selected profile therefore denotes a byte load with the LBU zero-extension interpretation, rather than proving a device instruction by disassembly appearance alone.

The host-only checker verifies all seven official expected byte encodings and the independently retained format/register source fields. It also checks all 2048 rd/rs1/imm combinations for encoding round trips. Those round trips check implementation consistency, not silicon behavior. All 16 single-bit mutations of the requested word cease to match `a3,0(a3)`: five change the fixed opcode, while eleven remain valid LBU encodings with different operands. Five invalid uint16 inputs and four missing/other-profile requests are rejected. A different-operand instruction is explicitly distinguished from an invalid opcode.

Read-only byte-exact replay, from the workspace root:

```powershell
python -B apk-analysis/tsl9-wch-resident-candidate-2026-10-21/instruction-reference/check-profile.py --check
```

The absolute script path works from another working directory. Replay verifies the source identities, provenance, field assertions, expected vectors, negative cases, exact report bytes and sealed member hashes. `--write` is create-only and refuses a sealed scope. No downloads, new tools, assembler/compiler invocation, firmware execution, network activity or hardware operation is part of this check.
