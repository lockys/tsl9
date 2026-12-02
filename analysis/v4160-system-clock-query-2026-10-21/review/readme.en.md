# Independent system clock query review

PASS: no blocking finding. The original ID2966 query18834 and derive1973C spans contain 214 bytes / 69 instructions. Final portable-verifier C11 and C++17 receipts each passed 7 groups / 1,414 checks with raw source proof enabled. `review.json` binds the current nine model files, dependency/tool inputs, compiler, actual x64 PE artifacts and final receipts. These are actual Windows builds through a portable entry, not evidence of a second host platform.

Independent MSVC C11 and C++17 `/W4 /WX` synthetic harnesses each passed 7 groups / 158 checks. Three mutated sources compiled in each mode; all six executions failed their required independent behavior assertions. These countercases reuse the first RCC read, omit AND255 before multiplication, or clamp a register shift instead of using its low5 bits.

The independent tests cover fresh MMIO/global reads,17-to18 multiplier remapping, alternate40023800 path, changed liveGP and liveA4 between effects, conservative partial guards/arithmetic, unsigned quotient masking, byte/halfword stores, budget/HALT/TRANSFER prefixes, and the exact typed ML bridge. Model addresses never become host pointers. Requests capture address/register state before an effect; accepted provider results update the destination afterward.

The query writes GP+108 twice with a separate prescaler/MMIO/table/global-read sequence in between. Both functions have no source stack frame, direct call, or A0-result assignment; RETURN is a raw/normalized target observation. The caller still must establish a known return route. Initializer-derived table contents do not establish lifetime, immutability or absence of aliases.

These are static source facts and synthetic host results. Chip-family naming and candidate documentation do not identify the physical SKU, installed resident, oscillator, runtime register meanings or real clock frequency. No original ISA execution/emulation, physical I/O, firmware BIN or OTA result is established. Parent sources, ROOT, D and prior seals were not modified.

`run-own.ps1` creates another Windows synthetic build when explicitly invoked (`-Cpp` selects C++17). It is a Windows evidence runner; no cross-platform validation is implied. The parent portable verifier is separately pinned by its final receipts. `prepare.py --raw-only` performs static r2 capture; fixture creation is intentionally create-only and is not needed for sealed readback.

Read-only sealed replay, from the workspace root:

```sh
python -B apk-analysis/tsl9-v4160-system-clock-query-2026-10-21/review/audit.py --check
```

The replay reads current source/receipt/PE/compiler hashes and sealed members, compares all original instruction bytes, verifies the six compiled countercase records, and reruns only the static source proof (50 rejected raw mutations). It does not rerun the original firmware or silently rebuild any model. The existing artifacts and dependencies must remain accessible at their recorded locations. The original source proof's sealed bilingual historical README is preserved byte-for-byte; this new review uses separate language files.
