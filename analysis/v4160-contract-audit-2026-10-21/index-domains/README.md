# Original fresh-index writer audit

The current 660-allocation C/C++ objects, 8,280 semantic RELA entries and 23 named undefined symbols are source-bound to `exports/v4160-residual-entry-stage.json`. Every admitted non-RAM witness section is checked against the original ID2966 image (76,800 bytes, model base `0x8000`). This audit allocates no new storage and leaves both data canonicals undefined.

| Byte / read | Known direct writers | Source-bounded conclusion |
|---|---|---|
| `GP+370 = 0x20004172`; LBU `0x17832`, LW `0x17844` at `1AAE8+4*i` | `0x17868`: `(zero_extend_U8(old)+1) % 7`, signed REM with positive dividend 1..256 | Every such completed write produces 0..6. The first indexed read precedes this write. |
| `GP+176 = 0x200040B0`; LBU `0xA146`, LHU `0xA158` at `1AB48+2*i` | `0xA0FA` and `0xA344`: `(zero_extend_U8(old)+1) & 3` | Every such completed write produces 0..3. `A054 → A0EA → A1F6 → A114 → A146` has a local CFG path avoiding `A0FA`; mode/getter tests do not constrain this fresh counter byte. |

The reset's original SW-zero loop at `186EE/186F2/186F4` spans `[20004080,2000C958)` and includes both bytes. The 128-byte initialized-data copy alone does not. A separate tail request at `A37C..A38C` passes `a0=GP+172, a1=0, a2=5` through nominal slot `40048`; if that original resident callee has the proposed memset semantics, it additionally zeros `GP+176`. That callee behavior remains conditional. The nearby clear requests at `17058`, `173B6` and `17C0A` request offsets `[360,363)`, `[364,365)` and `[376,379)` and do not cover byte 370.

The bounded scan covers 24,585 admitted instruction boundaries. It finds exactly these three directly GP-addressed overlapping stores, including a check for wider SH/SW overlap. It also resolves actual HI materializations, known direct ingress, absolute/relative target references and bounded GP-ADDI constant suffixes. There are 1,357 standard stores (1,126 with non-GP bases) and 1,117 compressed SW/SWSP forms. Their arbitrary parameter/indexed aliases, original resident effects, interrupt/DMA effects, and unknown indirect entry are not proved disjoint from the two bytes. The scan is not a global alias or noninterference proof. Normal-return CFG edges are conditional; graph reachability is not path satisfiability or runtime evidence.

Reset plus the known bounded writers supports an **inductive hypothesis**, provided all intervening writers and aliases obey the same bound. It does not establish that precondition for the original machine. Without it, the fresh U8 read domains remain:

| Base | Required domain | Bytes available through original end `1AC00` | Missing |
|---|---:|---:|---:|
| `1AAE8` | 1,024 bytes `[1AAE8,1AEE8)` | 280 | 744 |
| `1AB48` | 512 bytes `[1AB48,1AD48)` | 184 | 328 |

The conditional 0..6 and 0..3 domains would need 28 and 8 bytes respectively. No such narrowed object or canonical closure is proposed here. The shortest missing evidence is a source-bound exclusion or bounded contract for every other writer/alias between reset and each read, or an actual pre-read index guard. A later REM/mask does not supply that guard. The original outside-carrier bytes are not synthesized.

`report.json` contains exact raw contexts, r2 instruction rows, complete local CFG dominators/bypass path, current-object/source hashes, concrete writer/clear-request operands, and eight rejected raw mutants (mask, REM divisor, store byte, index scale, read width, clear count, reset width and end bound). Integer enumeration checks the two writer formulas; no firmware instructions are executed or emulated.

Read-only replay from the workspace root:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-contract-audit-2026-10-21/index-domains/check-domains.py --check
```

The replay reads the pinned local original image, current receipt/objects, independent ELF reader and local r2. It rechecks the report and own seal without writing. No network, hardware, target execution, native generation, ROOT edits or D edits occur.
