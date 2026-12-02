# Independent ID2966 code-continuation review

Passed; no remaining blocking findings. This host-only stdlib checker parses actual ELF artifacts and fixed original bytes. It runs no producer/compiler/linker, target program, emulator, network or hardware operation. Only this directory was written; D and previous sealed scopes remain unchanged.

Reviewed receipt: `experiments/tsl9-v4160-startup/build/extension-eb46b3d5c531432a8406c2a844792041/verification.json`, SHA-256 `1c95f5cb5960a767ee58ca4e0e488f60cc4d58c4b9ad5d2e2efb1a2591c1db85`. The 76800-byte original ID2966 has SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Coordinates use the retained `0x8000` analysis model, without physical identity/address attestation.

The separately sealed direct-expansion actual receipt SHA-256 `42c6f3383696ed21eae27ef61631d070379ef84f5de811aff783cc2e07da900a` is the preservation baseline, although the composite builds from core-flow. All old storage/flags/bytes, 227 global provider/view identities, 494 allocated local views and the complete 898-entry semantic RELA multiset survive unchanged. Four previous module inputs, the original RAM carrier/views and four ABS address literals are preserved.

| Actual check | Result |
|---|---|
| New admitted roots | All 47 ordinary direct UND identities, selected by actual control references |
| New bytes/partition | 4372B, 1526 instruction starts, 47 unique physical code fragments; no overlap or filled gaps |
| New symbols | 47 entry-fragment FUNC labels plus three original NOTYPE,size0 views; 50 providers share 47 captures |
| New references | 293 RELA: 229 raw controls plus 32 own-anchor pairs, including ten S-type lows |
| Nonzero addends | Seven references to five offsets in the real existing RAM OBJECT; no control addend or old-code interior reference |
| Total file bytes | 16372 code + 459 RO = 16831B, all exact original bytes |
| Allocations/RELA | 183 allocations: 182 file-backed + unchanged NOBITS35160; 1191 semantic RELA |
| RAM views | All 27 unchanged; fourteen are referenced by this module, with no fabricated values/storage |
| Current UND roles | 61 distinct addresses: 36 ordinary direct-only, 24 materialized-only and resident ROM |
| Raw indirect sites | 161 calls, 36 non-return tails/jumps; two retained finite local computed domains |
| Strict link/C++ | Actual logs reject only the exact 61 UND names with no strict ELF; C/C++ objects and witnesses are separately byte-identical |

The actual merged-object SHA-256 is `6cca5e2805b1bd9b6efde3ac1f4b43ddd8827d290b22645dfa4cfc3e9e07a333`; numeric-witness SHA-256 is `e83abdbbc234aeaec36dcf1dc0716ff303eb6255e1fba322a8445e2f1a2ea156`. Witness numbers supply no missing implementation/data and must not be executed or flashed.

Raw instruction widths/bytes, flow kinds, successors, reachable range union and physical instruction partition are independently checked. All roots are included; eleven retain outgoing local-domain dependencies. FUNC size means only its actual entry fragment, not complete logical function or original C ABI. Original `address_13346`, `address_17666` and `address_197b8` remain section-relative NOTYPE,size0 views; their separate FUNC helpers share exactly the same bytes/VA, with sizes672/58/6. No duplicate body or callable original type is inferred. The generic verifier remains unchanged, SHA-256 `f632d71b2129dd855fa4f47309da150d27d918c97c105c60a2add6a756896d53`.

Eight actual standalone fixtures are independently rejected in both modes: damaged control relocation, changed store-LOW addend, extra invented zero-byte allocation, missing-callee ABS masquerade, captured FUNC changed to ABS, and each of the three original NOTYPE views changed to FUNC. The latter mutations preserve body/section/value/size and alter only the type field; their helpers stay FUNC. The captured `81DE` fixture changes only `st_shndx`, retaining type2,size16,value0 and all code/relocations. Actual serialized path/hash/symbol metadata are cross-checked against each fixture. Generic composite's separate ABS countercase is a NOTYPE view, not the captured-FUNC test.

The initial standalone receipt `817b217eda514533a1226cddf76a8142` incorrectly identified the captured-FUNC fixture using the final typed-view path/hash. This finding was fixed without changing four sealed inputs or the root stage; the old receipt remains. Corrected final standalone receipt SHA-256 is `16ed3dfaa0d840a5ebaaed189a95bc0c7dcf87093082fe582c876a8513273eed`; actual captured fixture SHA-256 is `6a1b31dcf703ddd30d170589f2318a6dc4fa82e7377d91844a3eaa769d5b5e4f`.

The index-writer review's JSON/checker are hash-pinned, original contexts are compared, and limits are retained: normal completed reset clears the index; the known post-read REM/SB writes0..6. This does not establish all lifetime writers/aliases/ROM effects or first-read index<=6. The conservative u8 window still needs1024B while only280B remain, and no missing744B or seven-entry provider is generated. Its host checker was not executed by this reviewer.

`review.json` contains all physical intervals, per-root partial CFG results, reference/UND roles, indirect sites, actual negative evidence, RAM offsets, index-writer limits, input hashes and seven frozen document hashes. Read-only byte-exact replay from original W:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-code-continuation-2026-10-20/integration-review/inspect.py --workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea --receipt experiments/tsl9-v4160-startup/build/extension-eb46b3d5c531432a8406c2a844792041/verification.json --document experiments/tsl9-v4160-startup/README.md --document experiments/tsl9-v4160-startup/CODE-CONTINUATION.md --document apk-analysis/tsl9-v4160-code-continuation-2026-10-20/README.md --document apk-analysis/tsl9-v4160-code-continuation-2026-10-20/REPLAY-NOTES.md --document apk-analysis/tsl9-v4160-code-continuation-2026-10-20/NEXT-WORK.md --document apk-analysis/tsl9-v4160-code-continuation-2026-10-20/native/README.md --document apk-analysis/tsl9-v4160-code-continuation-2026-10-20/index-writer-review/README.md
```

Original W source/artifact paths are required; a copied review is not a self-contained destination build. Destination fresh-build comparison is separate parent evidence. Replay verifies exact report bytes and the three-member seal; `--write` refuses a sealed directory.

No complete program/data closure, remaining indirect domains, source C ABI, MCU/PCB, BOOT/ROM, physical memory/stack/IRQ or BLE/OTA compatibility is established. `target_ready=false`, `native_bin=false`; the original goal remains incomplete.
