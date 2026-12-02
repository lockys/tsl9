# BOOT2580 command → existing Flash-page host composition

The new numeric command adapter composes with the existing `FP_BOOT` engine through `bc_fp_program`. The independent harness links only `boot_command.c`, `boot_fp_bridge.c`, existing `flash_page.c` and `test-composition.c`. `feature.h` supplies the shared synthetic `tf_model` SRAM; `feature.c` and `ram_bridge.c` are unnecessary. No parent or existing model source was modified.

Both C11 and C++17 host builds exercise 13 groups and 28,572 assertions. A successful synthetic W command makes four original BOOT20E6 requests, writes 256 words and checks 616 primitive requests by original PC and order. It checks CSR clear, unlock keys, status49, erase destination, program stores and polls, final lock and CSR set. Each wrapper writes 256 bytes; the page is four wrappers. Flash status/MMIO/CSR effects are synthetic providers, not physical success or persistence.

The aligned command source is `0x200090AC`, within the same `tf_model` SRAM given to FP. Old `source_word` reads that SRAM directly on every iteration; these are not 256 provider callbacks. The live test changes each quarter's first word during CSR_CLEAR and changes every next word after the preceding store. All 256 values reaching the old engine's stores must equal fresh SRAM. A separate actually compiled mutant replaces FP_ADDRESS by a 256-byte FP_VALUE_VIEW snapshot before CSR_CLEAR. The unchanged harness rejects that mutant at its live-value assertion in both languages. Original bridge bytes remain intact.

At overall store68, HALT and TRANSFER leave 67 completed words: the first quarter and three words of the second. Two CSR clears and one CSR set remain; the adapter does no later readback/reply and does not silently resume that activation. Busy-poll budget and unknown status stop before stores. Unknown source bits pass to the synthetic store and remain unknown at readback, which halts on uncertainty. A definite readback mismatch returns silently without W reply. A source mutation after Flash-read2282 but before SRAM-read2288 proves the latter read is fresh. Inactive, invalid length and page96 issue no FP requests. Invalid bridge target/kind/argc/image/argument-knownness and null inputs are rejected.

`review.json` binds the exact positive receipts, actual countercase receipts and source hashes. `check-composition.py --check` reads receipts, executables, fixture/log hashes, parent sources and the complete scope seal without executing tests. Fresh test runs are possible with:

```powershell
& ./apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/verify.ps1
& ./apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/verify.ps1 -Cpp
& ./apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/countercase.ps1
& ./apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/countercase.ps1 -Cpp
```

Fresh runs create new build directories; they are not part of the already sealed snapshot. To replay that snapshot read-only:

```powershell
python -X utf8 -B apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/check-composition.py --check
```

This is host software composition, not target CPU execution/emulation, native ABI, a bootable BIN, BLE delivery, an identity packet, physical Flash or OTA readiness. No UID operation is exercised. Other BC request kinds are outside this W-only composition scope; the prior `reuse` audit records their remaining seams. The FP observer spin budget does not invent a target timeout.
