# Independent direct-successors integration artifact review

PASS, no blocking artifact findings. This checker independently parses actual ELF32/raw instruction fields and performs finite host arithmetic. It does not import/run a producer, compile/link code, execute/emulate RV32, use network/hardware, or modify ROOT/native/D/older seals.

Actual ROOT receipt: `experiments/tsl9-v4160-startup/build/table-extension-7698075fa486487aae0a3d0803f3e3e5/verification.json`, SHA256 `55ce65555d340f7d82b766c4ee2bc962f909fe7f26416b36d788faef5169d546`. The sole 76800B ID2966 carrier is SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; base8000 is a static analysis model, not physical attestation.

## Actual checks

- All315 prior allocations retain bytes/type/size/flags. All414 allocated global symbol identities and the multiset of1644 local views remain, including binding/visibility and the four original ABS address literals. All3174 prior semantic RELA records are preserved. The exact new Counter is1462, giving4636; these report fields are calculated from actual Counters and checked against actual receipts/plan.
- Actual totals:42350B code+1620B RO=43970 file-backed bytes,391 file-backed sections plus the original35160B NOBITS RAM=392 allocations. There are365 module providers plus the separately counted old12B7A NOTYPE,size0 real-code view;27 RAM views are unchanged. All eight old module inputs and frozen verifiers retain their hashes.
- New66 primary entries and72 finite case-target graph views produce2713 original instructions/8204B in68 code fragments. Shared D53C/E220 bytes are stored once. The separate2404B/772-instruction case union is exact, with no filled holes or duplicated old storage. Root-local gaps, other-root coverage and physical unions remain distinct. FUNC sizes mean entry fragments, not complete original C functions/prototypes/ABI. Caller-return continuation is an explicit inventory premise.
- Nine finite OBJECT carriers and nine original NOTYPE,size0 views describe756 relative-table bytes plus61 literal bytes. They do not claim whole original object extent. All275 relative expressions (old86+new189) have zero initial words, exactly one actual same-site ADD32/SUB32 pair, true code/table-base providers and explicit addends. The full list/Counter and modulo32 result match original words. Literal carriers retain original initial bytes; they are not zeroed. Both kinds reproduce all original linked bytes.
- Raw fields independently account for780 new controls and152 AUIPC/own-LOW pairs (106 I/46 S). All107 nonzero HI addends use the real old RAM carrier.128 GP access/address forms remain numeric references with unknown runtime contents, not value or ABI providers.
- Five new normal guard-fallthrough domains and all189 table entries are checked from original opcode/register/immediate fields:20/120/332/40/244B,72 unique instruction targets. Four literal reads have proven one-byte widths and source domains over all256 byte values:16B from `((u8+16)&255)>>4`, three15B windows from positive signed REM15. Original whole-object extent, arbitrary mid-block entry and corrupted state are not proved.
- Current actual code, including old315/new66/newcases, is independently partitioned into14161 instructions. All2799 raw direct sites and275 declared finite computed-control records are scanned against literal index-definition/read regions and the five guard/JR regions. No unsafe known incoming edge exists. Two external literal-region branches reach only the raw-verified10ABE restore/RET epilogue; one computed edge reaches EA4C's normalization start. These are current captured-code facts, not a whole-image or arbitrary indirect-entry claim.
- Four exact unchanged reset internal branches lack RELA by the retained original contract:186CA,186DA,186EA,186F4. Each is checked against the same prior reset section/offset/raw bytes and an internal instruction target. They are explicitly recorded; every new780 control still requires its actual semantic relocation. No general no-RELA exception is introduced.
- Actual transfers:174 indirect calls/51 nonreturn tails/315 RA returns;14 finite native domains comprise prior9 plus new5. All seven new unknown calls match actual PCs; the five new tails are exactly the guarded consumers. Unknown call targets/ABI and other prior runtime/physical gates remain unresolved.
- Current116 named UND/116 distinct VAs are47 direct-only,66 materialized-only,2 mixed andROM1, classified by actual reference types. AB02/137C0 each have one canonical NOTYPE,size0 UND with both direct and PCREL uses. The frontier differs from the previous116 despite equal totals. Strict linking fails for exactly these missing names and leaves no strict ELF; a numeric witness does not implement them.
- Newcase64 unique callsites reference38 different targets:31 sites/16 targets have actual providers,33 sites/22 targets remain UND. E246->8202 is a true existing provider. “22 unresolved targets” never means every callee external to the local case union is globally missing. The report includes the complete actual provider ledger.
- C11/C++17 actual merged object SHA256 is `4f3c17ada935b9a5f9b7a843dc545814d57ef603c5d8a4035e8b4adf7775b017`; witness SHA256 is `d476e6920cec4007e1b1b88bb9e0a369af81c7cc0836edca5a58e00e99b6c161`. Each pair is byte identical. Final standalone receipt32e5.../SHA f8292f63... and actual objects are independently checked; superseded drafts are not accepted.
- All23 actual standalone counterfixtures per language are rejected, including nine defined-view and two mixed-UND type-only mutations, captured-FUNC section-index-only ABS mutation, missing-callee ABS, initial-word/relocation/addend changes and unproved zero storage. A real four-record cancelling ADD/SUB pair retains all initial and linked allocated bytes but fails exact Counter multiplicity. Actual composite relative32, old-code-view ABS and selected-NOTYPE-view ABS cases are also checked; the latter is not misreported as a new-FUNC test.

## Explicit correction of prior report metadata

The sealed **post-table-code** report incorrectly labels `modes.c.old_semantic_relocations` and `modes.cpp.old_semantic_relocations` as3174; the correct old count for that previous stage is1559. This was a report-generation metadata error. Its original checker at line585 actually checked **1559+1615=3174**, and this review independently reopens the pinned earlier/result actual ELF objects and recomputes that exact semantic Counter equation in both languages. The previous source/report/seal remain unchanged.

`prior_report_corrections` records the old report path/fields, reported/correct values, original checker hash/exact gate line, both actual receipts and independently recomputed1559/1615/3174 evidence. The current authoritative baseline is correctly3174; this stage's metadata is derived as **3174+1462=4636** and checked against the receipts and plan. This correction does not alter actual current storage, functionality or artifact identity.

## Read-only replay and seal

Eight final documents were read and pinned, including the clarified38/16/22 callee statement in DIRECT-SUCCESSORS.md. The original workspace/historical artifacts are required. An explicit existing absolute `--workspace` permits a copied checker to verify those fixed inputs; there is no automatic disk search or substituted carrier.

```powershell
$w = 'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea'
python -X utf8 -B "$w/apk-analysis/tsl9-v4160-direct-successors-2026-10-20/integration-review/inspect.py" `
  --workspace $w `
  --receipt "$w/experiments/tsl9-v4160-startup/build/table-extension-7698075fa486487aae0a3d0803f3e3e5/verification.json" `
  --document experiments/tsl9-v4160-startup/README.md `
  --document experiments/tsl9-v4160-startup/DIRECT-SUCCESSORS.md `
  --document apk-analysis/tsl9-v4160-direct-successors-2026-10-20/README.md `
  --document apk-analysis/tsl9-v4160-direct-successors-2026-10-20/REPLAY-NOTES.md `
  --document apk-analysis/tsl9-v4160-direct-successors-2026-10-20/NEXT-WORK.md `
  --document apk-analysis/tsl9-v4160-direct-successors-2026-10-20/native/README.md `
  --document apk-analysis/tsl9-v4160-direct-successors-2026-10-20/triage/README.md `
  --document apk-analysis/tsl9-v4160-direct-successors-2026-10-20/materialized-review/README.md
```

Without `--write`, replay requires byte-exact report equality and verifies all three seal members. Sealed directories reject `--write`. There is no reconstructed runnable/flashable BIN. Hardware identity, BOOT/ROM, memory/stack/IRQ, all necessary functionality, remaining pointer domains and original BLE OTA acceptance remain unproved; target/native-BIN/OTA readiness stays false. Reviewer writes stop after sealing and successful read-only replay.
