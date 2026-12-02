# R20 independent static review

This directory is an independent native review of the fixed TSL9 runtime. It contains no new vehicle-control implementation and executes no original instruction stream.

* `expected-facts.md`: independently derived facts frozen before candidate reports were opened. Its SHA-256 is recorded in `verification.json`.
* `fresh-bounded-rows.json`: 353 fresh read-only r2 instruction records in 15 explicit ranges, each compared with original bytes and the pinned canonical listing.
* `synthetic-arithmetic.json`: 96 finite unsigned arithmetic rows and nine counterexamples; analysis only, not an emulator or proof of runtime behavior.
* `verify_independent.py`: reproducible bounded extractor and arithmetic audit. It pins runtime, canonical listing, r2 and Python SHA-256 values and refuses mismatches.
* `audit.md`: conclusions, independent comparison and unresolved boundaries.
* `comparison.json`: candidate evidence/report hashes and comparison findings after the freeze.
* `compare_candidates.py` and `comparison-supplemental-rows.json`: reproducible post-freeze comparison, including 222 additional fresh static instruction records. This comparison checks 501 native candidate rows, eight APK source identities, 21 source excerpt byte ranges and 26 APK-mapper native rows.

Both scripts default to `--verify`: they recompute the bounded observations and compare them with the saved JSON without writing files. They ignore only the fresh top-level UTC value for equality; the saved timestamps and freeze receipts stay byte-for-byte unchanged. `--emit` prints the complete recomputed artifact bundle to stdout only, for separate authoring with native `apply_patch`; it also performs no file writes. Neither script contains a report-writing helper.

Run the exact read-only commands from the workspace root:

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B 'apk-analysis/tsl9-function-hardware/twentieth-round/independent-review/verify_independent.py' --verify
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B 'apk-analysis/tsl9-function-hardware/twentieth-round/independent-review/compare_candidates.py' --verify
```

The scripts call existing r2 read-only with raw RV32 at base 0x8000 and perform no network operation. All persistent authoring is handled separately through native `apply_patch`.

The precise claim is static agreement of selected bytes and expressions. No original execution, emulation, ROM-provider behavior, hardware timing, physical alarm suppression or vehicle effect has been verified.
