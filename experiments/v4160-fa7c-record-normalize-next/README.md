# v4.1.60 0xfa7c bounded offline comparison

This experiment compares an independently written host C projection with a narrow byte-decoding RV32I/RVC interpreter for the original RV32 routine. The original BIN is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, image base `0x8000`, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. It must be present; the test verifies the full hash before extracting `[0xfa7c,0xfae6)`. All 106 bytes must match the recorded byte ledger, and every single-byte bit-0 mutation is rejected. Execution independently decodes instruction bytes, including operands and branch immediates. A valid but incorrect mode-2 `ori` encoding must produce a differential mismatch.

The interpreter follows the original per-instruction loads, stores, and branches. The C projection preserves their ordering and reloads through a single shared synthetic byte array. Four record-byte placements cover disjoint storage and aliases of each of `gp+284`, `gp+285`, and `gp+286`. Cases vary mode, record bits, last, and current including full-byte non-Boolean values; alias initialization necessarily overwrites the corresponding shared GP byte; duplicate effective initial states are removed per placement. The comparison checks the whole final memory and return versus tail edge. It does not compare a store-event trace, establish exhaustive equivalence, or prove the decoder itself correct. The interpreter supports only the instruction forms needed here and rejects unsupported encodings; it is not a general RISC-V emulator.

The synthetic address space is bounded, ordinary byte memory; addresses are valid and do not wrap, with no MMIO, concurrent mutation, faults, or executable-memory aliasing. The tail edge stops at `0x12a08`: no downstream provider or original firmware instruction is executed, and no device or hardware is accessed. Register state other than the return/tail decision is outside this projection; no private ABI, installed provider identity, peripheral behavior, or vehicle semantics are asserted. Source context: `src/native/receive/remaining_record_dispatch.c:5531–5662`.

## Run on this Windows host

```
python experiments/v4160-fa7c-record-normalize-next/test.py
python -O experiments/v4160-fa7c-record-normalize-next/test.py
```

The test invokes the existing Visual Studio Build Tools `vcvars64.bat` and `cl`, builds in the system temporary directory outside the repository, and unloads each DLL in a `finally` block before cleanup. It rejects a system temporary directory inside the repository. Six explicit static examples check independently specified final bytes and edge against both interpreter and projection. Five compiled C projection mutants test full-byte comparisons of last and current, mode selection, a stale current read, and a skipped state write when current aliases the record; each must be distinguished by the differential grid, and its first detecting case is printed. These observations concern final memory and edge only, not memory-access traces or fault behavior.

Both commands passed: **106 instruction bytes, 106 single-byte ledger mutations, six static examples, 1,088 unique differential cases, one opcode mutant and five C mutants detected**. `vcvars64.bat` emitted a missing `vswhere.exe` warning on this host; compilation and both runs nevertheless succeeded. Explicit checks remain active under `-O`.
