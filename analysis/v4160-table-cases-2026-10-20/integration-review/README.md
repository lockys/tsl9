# Independent table-cases integration artifact review

PASS, no blocking findings. This review reads actual ELF metadata, original admitted ID2966 bytes, pinned plans and retained evidence. The checker does not import or run producers, compile/link code, execute/emulate RV32, use network/hardware, or modify D or earlier seals.

Authoritative receipt:
`experiments/tsl9-v4160-startup/build/table-extension-1b1d208c38b248898a845717c0917c98/verification.json`
SHA256 `f00e6bfa2153423a262544d03642b7b290b87fe5328295d1b2f7b0d4e550f360`.

The fixed 76800-byte ID2966 carrier has SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Addresses use the retained analysis base `0x8000`; this is not physical memory attestation.

## Independently checked

- All 220 prior nonempty allocations retain size, type, flags and bytes. All 315 old allocated global symbols and 776 local allocated symbol views retain their identities/multisets. The full 1293 semantic RELA Counter is preserved; the exact difference is 266 declared records, totaling 1559.
- The actual stage has 20700 code bytes plus 547 RO bytes: 21247 file-backed bytes in 225 sections, plus the original 35160-byte NOBITS RAM, totaling 226 nonempty allocations. All 27 RAM address views remain unchanged. There is no hidden/overlapping physical allocation, zero-filled gap or added RAM initializer.
- The new 1968 code bytes partition into 683 original instructions, three physical fragments and 13 case-entry views. Every selected instruction is reachable under the explicitly bounded case CFG and caller-return-continuation premises. Shared instructions are stored once; every outgoing edge and call obligation remains explicit. Each FUNC size means entry to the shared physical fragment end, not the original function or C ABI.
- The three finite relative32 read domains are 28/28/32 bytes, with 7/7/8 entries and 6/7/6 unique case targets. Every target is an actual captured instruction boundary. The nested `1534A..15362` raw sequence proves `(u8 >> 2) & 7` over all 256 byte values using finite host arithmetic; it is not CPU execution. The first two guards/read sequences use the retained independently sealed source-domain proof.
- Each of the 22 actual ET_REL words starts at zero and has exactly one ADD32(35) and one SUB32(39). The checker retains all same-site records and checks the exact semantic Counter. It independently computes `(initial + sum ADD(S+A) - sum SUB(S+A)) mod 2^32` and compares the original word. ADD operands resolve to actual captured code; SUB operands resolve to their own actual table base. Linked witness bytes reproduce all original code/RO bytes. Raw encoded displacement is never also used as an initial word.
- Three OBJECT carriers describe finite read extents only. Their three original address identities remain NOTYPE,size0. Thirteen captured FUNC views plus those six symbols are 19 new module providers; 183 old providers give 202. The separate `12B7A` old-code NOTYPE,size0 view points to the unchanged real eight-byte old section and a pinned old instruction start `f240`; it adds no storage and is not an ABS body.
- Raw instructions independently account for all 216 new control references and three AUIPC/own-LOW pairs. All 14 new GP references identify nine addresses inside the existing RAM carrier; values and ABI remain unknown.
- Actual indirect-site counts are **163 calls, 40 nonreturn tails, 168 RA returns**. Five captured native finite dispatch domains comprise two prior8520 sites and three table consumers. This classification does not prove arbitrary external entries, actual runtime input values, table mutation behavior, every remaining indirect ABI/domain, or whole-program closure.
- Actual unresolved-reference roles are 69 ordinary direct-only identities, 22 materialized-only identities and resident ROM40000: 92 symbols/92 distinct numeric addresses, no mixed role. Strict final linking fails for exactly those names and leaves no strict ELF. Numerical witness assignments provide addresses, not implementations.
- C11/C++17 actual merged object SHA256 is `6e588f4185a508d00c9eb3486b55182e78804f816bd30700fdfc6a45fa084981`; linked numerical witness SHA256 is `a23925eaf2a09083f2d0bfa2a5ca4b1d5bd675bf2e7d5b2d28ecb6acc2b4b5d4`. Both languages are byte identical at each level.
- All 16 real standalone counterfixtures per language are rejected by this independent gate: control/LOW/relative-record changes, wrong initial words, ABS body/address substitutions, view-type promotion and extra unproved allocation. A real four-record same-site cancelling pair preserves all initial and linked allocated bytes but fails exact Counter multiplicity. The captured-FUNC fixture changes only its section index; each table-view fixture changes only its type. Actual fork raw-delta, SUB-to-ADD, old-view-ABS and generic selected-NOTYPE-view-ABS fixtures are also checked. The generic composite ABS example is not misreported as its own captured-FUNC mutation.

## Read-only replay

The original workspace and retained baseline/artifacts are required. An explicit existing `--workspace` also supports invoking this checker from a copied analysis folder without copying original input payloads into that folder. It does not search for alternate inputs.

```powershell
$w = 'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea'
python -X utf8 -B "$w/apk-analysis/tsl9-v4160-table-cases-2026-10-20/integration-review/inspect.py" `
  --workspace $w `
  --receipt "$w/experiments/tsl9-v4160-startup/build/table-extension-1b1d208c38b248898a845717c0917c98/verification.json" `
  --document experiments/tsl9-v4160-startup/README.md `
  --document experiments/tsl9-v4160-startup/TABLE-CASES.md `
  --document apk-analysis/tsl9-v4160-table-cases-2026-10-20/README.md `
  --document apk-analysis/tsl9-v4160-table-cases-2026-10-20/REPLAY-NOTES.md `
  --document apk-analysis/tsl9-v4160-table-cases-2026-10-20/NEXT-WORK.md `
  --document apk-analysis/tsl9-v4160-table-cases-2026-10-20/native/README.md `
  --document apk-analysis/tsl9-v4160-table-cases-2026-10-20/triage/README.md
```

Omitting `--write` requires byte-exact equality with `review.json`. A sealed directory rejects `--write`; `final-audit.json` covers this README, the checker and the report. Seven frozen delivery documents are pinned separately in `reviewed_document_hashes`.

Hardware identity, ROM/BOOT, physical memory/stack/IRQ, complete necessary functionality and original BLE OTA acceptance remain unproved. No runnable/flashable reconstructed BIN is supplied; `target_ready`, `native_bin`, hardware/OTA and target-execution gates remain false. Reviewer writes stop after sealing and successful read-only replay.
