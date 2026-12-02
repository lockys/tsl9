# Independent readable Flash model review

PASS with no blocking findings. The six frozen model files, two final build receipts, actual x64 PE executables and compiler hash were checked. Both existing host executables were replayed successfully: C11 and C++17 each report four groups and 60,774 synthetic checks. No compiler or RV32 program was run by this review.

The six source-map ranges total 294 bytes. Each is identical to the fixed ID2966 V4.1.60 source image and the original instruction rows in the sealed `flash-callers` proof. Manual review of `flash_contract.c:7-90` confirms operation ordering, MMIO PCs, 256-byte per-word transfer, ignored entry a1, destination alignment, GP+382 scale, timer argument1 and ordinary zero return. The model carries unknown bits and partial effects through its explicit backend. It preserves the original wrapper's absence of CSR masking and status49 writes.

The host poll budget is an evidence boundary; original poll termination is unproved. Tests cover the listed synthetic cases, including HALT/TRANSFER at every normal operation prefix, unknown status/GP/scale, budgets, unaligned-source transfer and u32 wrap. They are not a formal equivalence proof, original callback ABI proof, hardware Flash test or OTA validation. The separate 614-allocation native project and all 31 UND obligations remain unchanged.

`review.json` records six model source hashes, both receipts, actual host replay, source-range hashes, reviewed document hashes and the delivery helper hash. The helper is also independently reviewed in `../delivery-review/`; this review pins it without claiming that the host tests prove delivery behavior. No extra independent semantic tests were required after the existing bounded tests and source review passed.

One checker preparation mismatch was corrected before the accepted report: the sealed proof groups adjacent Flash helpers in one cluster, rather than one JSON key per function. The checker now indexes original instruction PCs and verifies each requested range's exact contiguous coverage. This was a reviewer schema correction, not a model or machine-evidence failure.

Read-only byte-exact replay from any directory, including the delivered analysis copy:

```powershell
python "C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea\apk-analysis\tsl9-v4160-resident-contracts-2026-10-21\model-review\audit_current.py" --workspace "C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea" --check
```

Replay reads the pinned original workspace inputs and executes only the two already reviewed x64 host synthetic-test executables. It does not write reports, compile, access the network, execute or emulate firmware, or use hardware. The checker refuses `--write` once `final-audit.json` exists. The seal covers this README, the standalone standard-library checker and `review.json`; external inputs are hash-bound in the report.
