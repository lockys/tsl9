# R32 — native BLE interrupt entry components

Previous goal turn: progress. R31 actual destination and sealed evidence passed a new read-only audit (187 product files,56 analysis files). Stage this exact baseline before edits.

1. Fresh static r2/raw-byte audit of complete BB18492..1849E and LLE8490..8516. Explicitly preserve the LLE first-instruction canonical-linear boundary caveat and check GP384 initialization without inspecting13E6A or13EFC/13F00.
2. Compile the deliberately incomplete mret-only authored RED stub and confirm original-byte mismatch. Archive exact inputs; then implement two genuine naked RV32 C/C++ assembly entry functions, no generic interrupt attribute, invented null guard or C prologue.
3. Verify exact original byte equality of both complete function bodies, saved/restored register slots,128B LLE frame, RAM provider loads and mret. Do not execute either original or reconstructed IRQ code.
4. Partial-link IRQ+existing reset+native clock; preserve8 unresolved layout symbols. No dummy final ELF/BIN, vector or main. Independently audit C/C++ source/object/relocation evidence and existing component preservation.
5. Back up changed root files; guarded update to C:\Users\locky\Documents\projects\re-tsl9; verify actual destination and seal hashes/receipts while preserving prior rounds.

Offline only: no network, API, original execution/emulation, BLE/CAN/UART/Flash/hardware, installs or physical flashing. Fixed server RuntimeV4.1.00 SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc is not an owner's V4.1.60 dump. Exact entry bytes do not prove physical core/PFIC/ROM IRQ context behavior, slot initialization, nesting, stack safety, final linker mapping or OTA compatibility.
