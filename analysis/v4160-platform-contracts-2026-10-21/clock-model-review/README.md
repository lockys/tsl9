# Independent readable clock model review

**PASS; no blocking findings.** Six exact source files under `experiments/tsl9-v4160-clock-contract/` match both final C11/C++17 receipts. Both real PE x64 executables were replayed, each exit0 with seven groups/36,602 synthetic checks. Their already-built freestanding RV32IMAC artifacts were parsed, never executed or rebuilt.

## Original source and semantics

The fixed ID2966 image SHA is `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Original `[1874A,18834)` is234B/93 instructions, SHA `e0debe8b77025cfb56144045a0aa7524b7a2cd2ad0bd3daa2d880408ad9758f5`. `raw-clock.json` retains a bounded static radare2 snapshot, cross-checked to every original byte/width. The checker independently decodes constants, compressed loads/stores/arithmetic, branch targets and return rather than treating source comments as evidence.

The model preserves first read1874E before frame decrement18754, all14 RMW pairs in order, and observable same-value writes187DE/187E2. SP+8/+12 are live numeric locations at entrySP−8/−4 modulo2^32; provider changes, partial known masks and counter wrap remain visible. These modeled addresses do not prove real stack validity.

The first loop masks bit17 with20000, writes liveSP12, reads/increments/writes liveSP8, then re-reads both as required. **4096 is the ordinary coherent-stack counter equality**, not the ready mask and not a guaranteed global bound under aliases. Exit samples status afresh at187BC. Cold18830 stores0 into liveSP12 and joins187CA; a provider may change that location before the branch. PLL bit25 and switch `(status&12)==8` loops have no original timeout. Host budget stops analysis before the next operation and retains all earlier effects.

Known AND/OR and carry masks are preserved; undecidable branches produce explicit unknown boundaries. The increment helper's reviewed transcription is checked against independent concrete enumeration over13,122 low/high-eight-bit abstraction patterns and131,072 assignments, including32-bit carry/wrap. This mathematical audit does not pretend to invoke the private compiled helper; actual host tests separately cover partial-known counters. Five source-map comparator mutations and three raw in-memory ELF mutations per language are rejected, without changing any model/artifact file.

The original93 instructions explicitly write no a0. `VC_RETURNED` is the model's own control result, **not an original success return value**. HALT/TRANSFER/budget/unknown stops keep prefix effects and do not falsely restore the frame.

## Actual compile-only RV32 evidence

| Property | C11 | C++17 |
|---|---|---|
|Object SHA|528d2f5a997aca44314e923b824b45cc49004e4a609a5a628bc33e428d406098|69dc2f0a126902a89d2fc3c4ae66ba2dc2f16cfee79d1353d9a4bec65ccb4b1e|
|ELF|32-bit LE, ET_REL, EM243, eflags1|Same metadata class, not byte-equal|
|Executable `.text`|2158B|2158B|
|Own true exports|vc_init40B; vc_clock1534B|vc_init40B; vc_clock1534B|
|Actual named UND|0|0|
|RELA|150|150|

Each150-record set has types16:35,19:35,44:27,45:18,51:35. Non-RELAX targets point to true local executable instruction storage;35 null-symbol RELAX hints are not missing providers. Exact own exports are GLOBAL FUNC with ordinary section storage, not ABS/stubs. Raw mutations of machine identity, `vc_clock` SHN_ABS and SHN_UNDEF are rejected by the same inspector.

Zero static UND in this own `vc_*` API does not supply its caller/backend, original1874A ABI, resident implementation or the whole firmware's31 original contracts. The entire C/C++ object hashes differ. No byte identity, original-ABI replacement, target link/run or physical clock behavior is claimed.

## Recompute and limits

```powershell
python -B apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/clock-model-review/audit_current.py --check
```

`--check` verifies six source pins, original234B, saved raw snapshot, both receipt/EXE/compiler hashes, actual RV32 ELF and sealed members, replays only the two inspected host executables, and compares `review.json` byte-for-byte. It does not invoke compilers, radare2, a target, emulator, hardware/network or modify model/ROOT/D/old seals.

Host cuts cover each of41 provider positions on the tested normal path for HALT and TRANSFER (82 cases/language). Delayed readiness,4096 ordinary samples, fresh-state reversal, live stack mutation, wrap, unknown bits and indefinite-poll budgets are covered; this is not exhaustive enumeration of every dynamic execution prefix. Crystal/frequency, chip/board, real MMIO, IRQ/caller ABI and OTA readiness remain unproved.
