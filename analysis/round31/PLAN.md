# R31 — native reset and startup clock components
Previous turn classification: progress. R30 product177files/analysis85files, destination tests and exact manifests passed fresh audit this turn.

1. Preserve verified R30 product, manifest and destination receipt; stage177files without modifying prior rounds.
2. Independently audit fixed target reset bodies and SystemInit1849E..18588; separately check cached official candidate ROM callback declarations and evidence gaps. No fetched dependencies or original target execution.
3. Port complete Runtime SystemInit to freestanding C/C++ with ordered MMIO, 4096-iteration initial wait and original unbounded later waits. Host tests use bounded synthetic providers; native RV32 wrapper uses actual volatile32 accesses at only observed addresses.
4. Author genuine RV32 naked reset assembly glue within C, setting gp/sp before C, linker-symbol data/zero loops, CSR/mtvec/mepc and jump40000. Preserve unresolved layout/vector/main obligations instead of inventing a linked firmware.
5. Test-first host RED/GREEN, native C/C++ compilation, object/relocation/stack review and independent audit. No dummy function stubs to obtain a misleading final ELF/BIN.
6. Back up changed R30 files and update C:\Users\locky\Documents\projects\re-tsl9 via guarded manifested copies; verify actual destination and retain all sealed prior evidence.

Fixed inputs are server V4.1.00 Runtime32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc and BOOT650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb. They are not the owner's V4.1.60 dump. Original13EFC/13F00 constants and13E6A dispatch body excluded. Offline only: no network/API, original execution/emulation, BLE/CAN/UART/Flash/physical operations or installation. No MCU macro/pinmap/physical ROM identity is inferred. This is work on components shared by full/hybrid approaches, not a choice of final image strategy.
