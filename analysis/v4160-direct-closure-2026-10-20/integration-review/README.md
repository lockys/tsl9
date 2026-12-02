# Independent finite direct-closure artifact review

Passed; no remaining blocking findings. This host-only stdlib checker parses actual ELF artifacts and fixed original bytes. It runs no producer/compiler/linker, target program, emulator, network or hardware operation. Only this directory was written; D and earlier sealed scopes remain unchanged. “Direct closure” describes the admitted reference frontier, not whole-firmware closure.

Reviewed receipt: `experiments/tsl9-v4160-startup/build/extension-21c482fa6a114710b2f38cb4d082fa10/verification.json`, SHA-256 `f9ffe27c3a912b44695c093cf53bb1034db2850d02cb4f5ecea2cafd20f4e912`. Original ID2966 is 76800B, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; coordinates use the retained `0x8000` analysis model, without physical address or hardware identity attestation.

Preservation is independently checked against sealed code-continuation receipt SHA-256 `1c95f5cb5960a767ee58ca4e0e488f60cc4d58c4b9ad5d2e2efb1a2591c1db85`: all 183 previous allocations, storage/flags/bytes, 277 global provider/view identities, 668 allocated local views and the complete 1191-entry semantic RELA multiset remain unchanged. Previous five module inputs, four ABS address literals and the real RAM carrier/views are retained.

| Actual check | Result |
|---|---|
| New roots/bytes | All 36 prior ordinary direct UND roots plus191C6; 2360B in 37 physical sections |
| Instruction partition | 773 unique instruction starts match raw CFG, ranges and physical fragments, without holes/overlap |
| New symbols | 37 entry-fragment FUNC labels and original191C6 NOTYPE,size0 view: 38 providers share 37 captures |
| New semantic RELA | 102: 72 controls and 15 own-anchor AUIPC pairs, including one S-type low |
| RAM references | 15 nonzero references to 15 offsets of the true existing OBJECT carrier; no new views/storage/values |
| Total bytes/allocations | 18732 code +459 RO =19191B; 220 allocations =219 file-backed +unchanged NOBITS35160 |
| Total RELA/RAM views | 1293 semantic RELA; all 27 RAM views unchanged |
| Actual current UND roles | 24 distinct addresses: resident ROM has direct control evidence; the other23 are materialized-only |
| Raw indirect sites | 163 calls and39 non-return tails/jumps |
| Domain counts | Two retained8520 domains in captured native code; two separate bounded source-table dispatch domains |
| Strict link/C++ | Exact24 missing names cause actual strict failure with no strict ELF; C/C++ objects and witnesses separately byte-identical |

Merged-object SHA-256: `31c8aaffed8c0cbd0e5655edd8834b0786e5890f0b79d868e909c3881f375dd1`. Numeric-witness SHA-256: `d02d7c7be60543e6e1103bfef2aa4bfa8ac61decbbc8f8014274f927be05f0c3`. Witness numbers supply no missing code/data and must not be executed or flashed.

Every admitted raw instruction width/byte, flow kind, successor, range and physical boundary is checked. FUNC size denotes only its actual entry fragment, not original logical function extent or C ABI.191C6 preserves its prior materialized identity as a real code-section NOTYPE,size0 view; its separate FUNC helper shares the same90B. Six new aligned `JAL ra,191C6` sites are verified against original bits, current semantic references and the pinned follow-up proof. The prior HI20 use is retained. Standalone's only two UND require the parent's real RAM OBJECT and existing232B FUNC16CC4; no ABS implementation or alias stub substitutes for them.

Six actual negative files in each mode fail independent gates: damaged control relocation, changed store-LOW addend, invented zero-byte allocation, missing standalone callee16CC4 replaced by ABS FUNC, captured FUNC8202 with only `st_shndx` changed to ABS, and original191C6 view with only NOTYPE changed to FUNC. Body bytes/relocations and all other symbol fields are preserved in the last two mutations. Actual fixture paths, hashes and serialized original/mutated/helper records are rechecked. The composite's separate ABS countercase is a NOTYPE-view test, not the captured-FUNC test. Standalone receipt SHA-256: `78659f84310dd183c4a442e0063a8ffb2a9b2e528ac42f326462cf1667ea768f`.

Secondary materialization evidence is separately pinned: JSON SHA-256 `0abb1bd0f026ee6a0a545d1b12c95167520c7beb45276db0e269f2a2706dcb3d`, checker SHA-256 `bf71bbb3dfc4219cb7d9cf2724f43b3ed4c350888c0af355cfdfba9e94224652`. Its snapshot is the previous eb46b artifact's24 materialized identities/26 HI references, not this stage's23; new191C6 provisioning is audited separately.

For tables1A680/1A6B8 this review independently checks raw unsigned limit6 guards, scale4, LW, base addition, JR, original28B views, signed/u32 displacement equivalence and mod32 target arithmetic. Each has seven entries, with six/seven distinct target instruction starts. Context hashes and bounded first-instruction evidence agree. These are minimum observed read spans and conditional fixed-image target domains, not complete original objects or full case handlers. The actual current allocations contain neither table nor those case targets. `source_table_bounded_dispatch_sites=2` is separate from `known_local_computed_dispatch_sites=2`; `table_native_RO_and_target_closure_provided=false`. Recorded secondary three raw/six index rejections remain source-proof evidence; this reviewer does not execute its checker. Guard bypass, mutable table, arbitrary entry, fault/IRQ and hardware acceptance limits are retained.

`review.json` records actual intervals, all per-root partial CFG results, raw direct/PCREL/indirect references, UND roles, RAM offsets, actual negative fixtures, secondary limits, input hashes and seven frozen document hashes. Read-only byte-exact replay from original W:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-direct-closure-2026-10-20/integration-review/inspect.py --workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea --receipt experiments/tsl9-v4160-startup/build/extension-21c482fa6a114710b2f38cb4d082fa10/verification.json --document experiments/tsl9-v4160-startup/README.md --document experiments/tsl9-v4160-startup/DIRECT-CLOSURE.md --document apk-analysis/tsl9-v4160-direct-closure-2026-10-20/README.md --document apk-analysis/tsl9-v4160-direct-closure-2026-10-20/REPLAY-NOTES.md --document apk-analysis/tsl9-v4160-direct-closure-2026-10-20/NEXT-WORK.md --document apk-analysis/tsl9-v4160-direct-closure-2026-10-20/native/README.md --document apk-analysis/tsl9-v4160-direct-closure-2026-10-20/materialization-review/README.md
```

Original W paths are required; a copied review is not a self-contained destination build. Destination fresh-build comparison is separate parent evidence. Default replay verifies exact report bytes and the three-member seal; `--write` refuses a sealed directory.

Remaining pointer/table/data closure,1AAE8 lifetime index, original C ABI, MCU/PCB, BOOT/ROM, physical memory/stack/IRQ and BLE/OTA compatibility are unproved. No synthetic table capability or later scope is included. `target_ready=false`, `native_bin=false`; the original goal remains incomplete.
