# Independent ID2966 direct-expansion artifact review

Passed with no remaining blocking findings. The host-only stdlib checker independently parses the actual successful C/C++ ELF artifacts and fixed original bytes. It does not run a producer, compiler, linker, RV32 program, emulator, network request or hardware operation. Only this review directory was written; prior seals and D were not modified.

The reviewed receipt is `experiments/tsl9-v4160-startup/build/extension-630c4e02212949b9b3484eb870ae1b82/verification.json`, SHA-256 `42c6f3383696ed21eae27ef61631d070379ef84f5de811aff783cc2e07da900a`. Original ID2966 is 76800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Coordinates use the retained `0x8000` analysis model; no physical address or hardware identity is attested.

Although the composite build bases on core-flow, preservation is separately checked against the actual authoritative frontier receipt SHA-256 `c24635aae7a2ef36f8322e313a5fb5f8eec85d9976a1c41d2e4c06a3133ddefc` and its sealed independent review. All old allocated storage, flags and bytes, 156 global provider/view identities, 265 allocated local views and the entire 587-entry semantic RELA multiset remain unchanged. The previous three module inputs are identical; four ABS address literals remain constants rather than implementations.

| Actual check | Result |
|---|---|
| New admitted roots | All 71 actual prior direct UND roots, including difficult cases |
| New physical code | 4932 reachable bytes in 73 fragments, including two cold fragments |
| Instruction partition | All 1759 unique instruction starts agree between CFG and physical fragments; no conflicting boundaries or duplicated allocation |
| New entry symbols | 71 true FUNC labels; each size describes only its entry's actual fragment |
| Total file bytes | 12000 code + 459 RO = 12459 bytes, all exact original bytes |
| Allocations | 136 total: 135 file-backed and the unchanged 35160-byte NOBITS carrier |
| Semantic references | Old 587 + exact new 311 = 898 RELA |
| New raw references | 181 controls, 64 ordinary pairs including nine S-type lows, and two explicit LOW-free self-PC HI anchors |
| RAM | 36 nonzero references to 30 offsets of the real RAM carrier; ten existing address-only views preserved; total 27 views unchanged |
| Current UND frontier | 69 distinct addresses: 44 direct-only, 21 materialized-only, three mixed-use and resident ROM |
| Raw indirect sites | 138 calls and 34 non-return tails/jumps; two sites have a certified finite local dispatch domain |
| Strict final link | Actual log contains only the exact 69 missing names; no strict ELF exists |
| C/C++ equality | Actual merged objects and numeric witnesses are separately byte-identical |

The merged-object SHA-256 is `f2993502432c3da6619d0ab8bfc5c7f1bb35c86af3023f58139bc9e144fe0b89`; numeric-witness SHA-256 is `91dcc96bc162689457db848aba30521c9015cd1f511a067380c6b8534643001e`. The witness supplies only numeric missing-address bindings to compare original positions and bytes. It supplies no missing body or data and must not be executed or flashed.

Each root's raw widths, instruction bytes, flow kind, successors, reachable ranges, holes and outgoing local-domain edges are checked. Every selected instruction is reachable under the stated caller-continuation and admitted local-dispatch premises. Physical allocation equals exactly the union of admitted reachable instruction bytes. `12B24` retains a 52-byte entry fragment and eight-byte cold fragment around 34 unallocated bytes. `14D2E` retains a 36-byte entry fragment and 12-byte cold fragment around 1864 unallocated bytes. Outside direct targets retain actual providers or true UND through exact original-bit semantic references. No whole logical function size, callee-return behavior or C ABI is inferred.

The separately sealed dispatch proof SHA-256 `652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9` and checker SHA-256 `8f7469d2232fa74fb4fdf59a0010e5ec9ece43acc0abde986289bfaba9f0ea9c` are pinned. This review independently checks the original 168-byte/55-instruction partition, incoming edges, unsigned guards and masks, the 15 SB instructions plus RET, and both finite target formulas. The 62 bytes at `855A..8598` are proved reachable instructions, not gap padding. `8550` and `85AE` use exact self-PC HI20 references without fabricated LOW relocations. Their computed sites `8556` and `85B6` keep their raw tail/call classification. The second dispatch's conditional return to `85BA` is kept distinct from the first dispatch's incoming RA. The proof assumes its local single-entry model; exact live runtime input, arbitrary entry, faults, interrupts and memory validity are not established. This reviewer does not execute the certificate's checker.

Actual relocation roles exposed a third mixed-use address, `13346`: HI20 at `13D94` and JAL at `13DC2`. Together with `17666` and `197B8`, it retains one address identity with both materialized and direct-control evidence. Initial documentation's two-item/46-code count was corrected before sealing. There are 47 ordinary missing code identities, or 48 directly referenced UND identities including ROM. Prefixes do not prove implementation or original type. All 69 actual role records and reference sites appear in `review.json`.

Five actual standalone negative artifacts in both language modes fail independent gates: damaged control relocation, changed store-LOW addend, changed self-PC HI addend, missing callee `8A56` replaced by an ABS FUNC with no body, and captured FUNC `81AA` with only `st_shndx` changed to SHN_ABS. The latter preserves type2, size6, value0, body bytes and relocations. Final standalone receipt SHA-256 is `ec405a9f737df35a2f603397b724069156323ce74b38c81b6cc10099403681a4`. The generic composite's separate actual countercase remains a NOTYPE address-view mutation, not a new FUNC replacement test.

`review.json` records original physical intervals, all per-root partial CFG results, direct/PCREL/self-PC references, indirect sites, source/receipt/artifact hashes, actual negative evidence, RAM offsets and eight frozen document hashes. Read-only byte-exact replay from original W:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/integration-review/inspect.py --workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea --receipt experiments/tsl9-v4160-startup/build/extension-630c4e02212949b9b3484eb870ae1b82/verification.json --document experiments/tsl9-v4160-startup/README.md --document experiments/tsl9-v4160-startup/DIRECT-EXPANSION.md --document apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/README.md --document apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/REPLAY-NOTES.md --document apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/native/README.md --document apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/dispatch-review/README.md --document apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/address-review/README.md --document apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/NEXT-WORK.md
```

Replay requires original W input/artifact paths. A copied review is not a self-contained destination build; destination fresh-build comparison is separate parent evidence. Default replay validates review bytes and the three-member seal, and `--write` refuses a sealed directory.

This scope does not establish the `1AAE8` first-read domain, complete data/program closure, remaining indirect domains, original C ABI, MCU/PCB, BOOT/ROM, physical memory/stack/IRQ or BLE/OTA acceptance. No tail bytes are borrowed or filled. `target_ready=false`, `native_bin=false`; the original goal is incomplete.
