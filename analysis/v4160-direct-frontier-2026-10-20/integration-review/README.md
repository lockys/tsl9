# Independent direct-frontier integration review

PASS for this bounded static artifact contract, with no blocking findings. The reviewer did not execute producer/compiler/linker/RV32/emulator/network/hardware and did not modify ROOT/native/D or older seals. Hardware, physical stack/RAM/ROM/IRQ ABI and OTA acceptance remain unproved; this is not a runnable or flashable rebuilt BIN.

Authoritative ROOT receipt: `experiments/tsl9-v4160-startup/build/table-extension-e1083b45264141229a6826f85a13b0b4/verification.json`, SHA256 `2001fc4b15274f6ce8b7c4ae9c21ab7e18f5010dc70f3a9cfc3ae2abc1e3063c`. Actual C/C++ merged objects are byte-identical (`ee9b762e7803d84e9becdf17166cb4325093aca708a09e2df1467736ee3d2ce2`), as are numeric-only witnesses (`7d28b600ab830b05569a58c7025c4960940595b65d03c647a578736ba9be0172`).

Actual artifact totals:52874B code+3008B RO,545 nonempty allocations(544 file-backed plus35160B NOBITS),6256 RELA,533 module providers,two old-code views,27 RAM views,534 relative words. Original453 allocations/bytes/type/flags,568 globals and3061 locals are fully preserved, including unnamed SECTION views and binding/other fields. Current totals are667 globals,3461 locals(2915 named+546 SECTION). Semantic Counter values are computed as5765 old+491 new=6256; older metadata errata stay scoped to their immutable reports.

All84 actual ordinary direct identities, necessary followups and four finite case graphs are matched to pinned raw-source CFGs:3312 unique code bytes in88 physical fragments/1120 instructions. The150B1805A coalescing uses only94+56 visited bytes. All140B/17RELA of the true old13D48 FUNC remain once; seven actual new-to-old encoded controls target it. No new cross-section operand-free fallthrough is introduced, and all six prior numeric-witness adjacency contracts remain intact. Original mixed address identities and bounded RO address views remain NOTYPE0 with separately named real FUNC/OBJECT helpers. FUNC sizes describe physical entry fragments, not complete original functions or C ABI.

Six new relative words begin at zero, retain exactly one ADD32/SUB32 pair each, and reconstruct original words; all528 previous expressions remain. Current full known direct and534 finite computed edges are scanned for guard/literal/setup bypass. Fourteen relative-table consumers plus two retained8520 self-PC domains give16 known finite native domains. The new1808E table uses a fresh unsigned byte and unsigned<=5 guard; no later REM is used to constrain an earlier read. Actual raw sites are178 indirect calls,56 non-return tails,436 RA returns. The65 named UND/65 distinct VAs classify by actual reference roles as9AE4/F666 direct-only,62 materialized-only andROM1,with no mixed UND. No newer residual-code study is included.

The three source-copy windows19CA8/19D08/19D68 are96/94/106B,296B total, with the19D66..19D68 gap excluded. Independent raw/helper CFG and read-width checks cover byte paths, alignment prefix, nine-word36B unroll and word/byte tails. Closed interval arithmetic verifies16 alignment cases per N, exact[0,N) source-byte coverage, and the actual caller source/N/SP-destination fields. The conclusion is conditional on normal entry, actual caller-SP destination expression,D>=32 and D+N<=UINT32_MAX/no32wrap. Physical destination validity and ABI are not asserted. Current known caller/helper ingress is checked separately.1AB58 base and1AAE8 lifetime/missing extent remain true UND; no full8B substitute is admitted.

Final standalone receipt `native/build/f6a8f4f959354f0894700a8a08d53251/verification.json` is pinned. Each language's22 actual negative files are reopened/hash-checked and independently rejected: raw-source byte changes, control/own-LOW errors, relative algebra/initial/multiplicity errors, final-byte-identical cancelling pair, actual FUNC-to-ABS, seven NOTYPE-to-FUNC views, missing-callee ABS and zero-gap storage. All three conditional-source mutations change only their carrier's first byte. Strict44 standalone and65 composite unresolved-name sets are exact fatal logs with no emitted ELF; witness ABS numeric values are not implementations.

Nine final documents are read and pinned in `reviewed_document_hashes`. `documented_corrections` points to `DOCUMENT-CORRECTIONS.md`: the sealed producer README's wording15 finite tables is retained unchanged but corrected to13 relative tables+two self-PC domains=15 prior domains. Current counts are14 relative tables+two=16 domains. This is a document classification correction, not a source/artifact failure; producer README/seal hashes remain unchanged.

## Read-only replay

From W:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/integration-review/inspect.py --check
```

From a copied identical checker, keep original read-only input locations:

```powershell
python -X utf8 -B inspect.py --workspace 'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea' --check
```

This re-parses actual artifacts and reproduces `review.json` byte-exactly, then checks the seal's three authoritative members. It never builds or writes. Original W inputs must exist; historical receipts are not retargeted to D. `--write` refuses a sealed directory. `precheck.py` and `preliminary-evidence.json` record the earlier preparation stage only; final replay is self-contained in `inspect.py` and does not import or depend on that preliminary helper. The authoritative seal covers `inspect.py`,this README and `review.json`.
