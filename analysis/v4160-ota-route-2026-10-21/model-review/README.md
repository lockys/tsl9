# Independent V4.1.60 OTA model review

PASS with no blocking findings. All six final model files and both final receipts were hash-checked. Actual C11 and C++17 x64 PE executables were inspected and replayed successfully: each reports six groups and427,249 synthetic checks. This review did not compile or execute firmware.

All242 original instruction rows in the three source-map ranges (718 bytes) were reassembled from the sealed protocol proof and compared with the fixed ID2966 source image. Manual source review confirms U/S/W/E/R controls, raw-zero UID matching, saved versus live S mode, W unsigned page arithmetic/alignment, four delegated quarters, Flash-before-live-source comparisons, FF mismatch, full1026-byte echo, null-allocation silence, and TX followed by the release tail. New tests explicitly cover callback-time source mutation, R28 and RFFFF, unknown values and every normal-path operation prefix interrupted by HALT/TRANSFER.

`OC_PROGRAM256(target9C0A)` remains a real delegated dependency. Pinning that worker's64 original bytes does not implement its CSR/status49/MMIO effects in this model. Reply views are host-owned representations, not original SP or C ABI claims. Polls, resident behavior, parser/registration, transport, physical persistence, hardware IRQ/timing and full OTA/rollback remain unproved. Synthetic tests do not prove exhaustive equivalence or a working device update; `OTA_ready=false`.

`review.json` contains the common six-source/two-receipt schema, actual executable replay evidence, protocol evidence pins and source review limits. Master publication documents and delivery helpers are outside this bounded model review. `SOURCE-REVIEW.md` preserves the earlier source-only snapshot and its recommendations; the final accepted artifact/test result is `review.json`.

Read-only byte-exact replay from this workspace or a delivered analysis copy:

```powershell
python "C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea\apk-analysis\tsl9-v4160-ota-route-2026-10-21\model-review\audit_current.py" --workspace "C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea" --check
```

The standalone checker reads fixed original-workspace inputs and executes only the two pinned x64 host synthetic-test executables. It writes nothing during `--check`, invokes no compiler, emulator, network or hardware, and refuses `--write` after sealing. The seal covers the standard-library checker, final report, this README and preserved source-review note. External model/protocol sources and receipts are hash-bound by the report.
