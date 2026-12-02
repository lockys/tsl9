# Independent direct-followup integration review

PASS for this bounded static artifact contract; no blocking findings. This is not a runtime, hardware, ABI or OTA acceptance result. `target_ready`, `native_bin` and `ota_verified` remain false. The reviewer did not invoke the producer, compiler/linker, RV32 target, emulator, network or hardware, and did not write ROOT/native/D or older seals.

The actual final receipt is `experiments/tsl9-v4160-startup/build/table-extension-fbd62902b4e24698974e11070d800cfb/verification.json`, SHA-256 `6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25`. Both C/C++ merged objects are `5d6b36e2c1ea29d3749b8e556f3f582ff8fff26499c5124ced31c0d8ab475524`; numeric witnesses are `1843d86caef9a8d632cd7f2201ae90d33a021c7bedac6242e32394125ee8b867`.

Independent raw ELF parsing verifies 49562B code +2688B RO, 453 nonempty allocations (452 file-backed plus35160B NOBITS), 434 module providers, two real old-code views, 27 unchanged RAM views, and528 relative32 expressions/1056 ADD32-SUB32 records. Every old392 physical allocation and global/local identity is preserved. Local preservation includes unnamed SECTION symbols: baseline2600 total =2207 named+393 unnamed SECTION; current3061 =2607 named+454 unnamed SECTION. Baseline498 allocated globals are preserved; current568. Section types/flags and symbol binding/other fields are checked, not only names and values.

The semantic RELA Counter is computed as actual4636 old +1129 new =5765 total, retaining duplicate same-site records. The older post-table-code report erratum is copied unchanged into `prior_report_corrections`; no old report/seal was modified and its historical mistaken metadata is not used as this stage's baseline count. The four unchanged no-RELA internal reset branches remain limited to their exact prior section, original offsets/raw bytes and internal instruction targets.

AD48..ADB8 reuses the original112B executable section, its true FUNC and all26 old RELA once. Actual AD46 C.J targets ADB8; ADD2 C.J targets AD48 with a real provider relocation. There is no new-to-old fallthrough. New1578A-to1578C fallthrough requires and verifies actual numeric-witness section adjacency. FD6A is a genuine NOTYPE,size0 old54B instruction-boundary view; old12B7A remains. Six original code-address names remain NOTYPE0 alongside separate fragment FUNC helpers; five RO address names remain NOTYPE0 beside bounded OBJECT carriers.

All253 new relative words start at zero and have exactly one real ADD32/SUB32 pair, producing the original words; all275 old expressions remain unchanged. Current-known direct and528 finite relative computed edges are scanned for ingress: all13 relative table domains (including the retained bit-selected domain), the prior8520 domains, retained literal regions, and four new local literal read domains retain their required premises. Four new literal windows are16+16+16+8=56B observed reads, not original complete objects. The253-word table is1012B; no1AAE8 missing bytes were admitted. Normal call-return continuations and finite host arithmetic are static premises, not CPU execution evidence; arbitrary indirect entry, global alias absence and original ABI remain unproved.

Actual raw sites:177 indirect calls,54 non-return indirect tails,368 RA returns;15 finite native domains comprise13 relative consumers plus two8520 self-PC domains. The145 named UND/145 distinct VAs classify by actual relocation use as82 direct-only,60 materialized-only,two mixed(EDF2/1552A),ROM1. The finite-case proof's older42provided/54unprovided snapshot is distinguished from the final merged96 distinct targets:45 provided/51 UND.

The final standalone receipt `native/build/01d15821c2d6452c836791c55dd30dea/verification.json` is pinned. All27 actual negative artifacts per mode were reopened/hash-checked and rejected by independent gates, including captured-FUNC ABS, original/UND NOTYPE-to-FUNC, FD6A ABS, wrong own-LOW, wrong relative algebra, unchanged-final-byte cancelling pairs, and unproved zero storage. Strict148 standalone and145 composite unresolved names are exact fatal log sets with no resulting ELF. Numeric witness ABS values are diagnostic address bindings and do not provide missing implementations. Eight final documents are read and hash-pinned in `reviewed_document_hashes`.

## Read-only replay

From the original W workspace:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-direct-followup-2026-10-20/integration-review/inspect.py --check
```

From a copied checker, explicitly retain the original read-only inputs:

```powershell
python -X utf8 -B inspect.py --workspace 'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea' --check
```

`--check` (alias `--replay`) re-parses actual artifacts and reproduces `review.json` byte-exactly, then verifies the seal's three member hashes. It never creates a build or writes results. The copied checker must match the pinned original checker and original W inputs must exist; historical receipts are not retargeted to D. `--write` refuses a sealed scope. The only admitted modifications for this review were this directory's `inspect.py`, `README.md`, `review.json`, and final seal.
