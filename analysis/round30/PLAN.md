# R30 — GATT ingress in C/C++

Status: implementation and offline verification in progress. No target execution.

Fixed input: server V4.1.00 runtime SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc. Not a dump of the owner's installed V4.1.60.

1. Preserve and stage the verified R29 product (165 files), root manifest and verification receipt.
2. Independently audit complete 0x8B2E receive callback and 0x19A94 portable table carrier / ROM304 registration component. Exclude credential instruction constants 0x13EFC/0x13F00 and the command-dispatch body.
3. Write parser and binding public contracts and failing synthetic tests first. Implement the 153-instruction receive body as freestanding C, calling the already reconstructed DA 0x81B0 clock directly. Retain 0x13E6A as an explicit provider, including HALT/TRANSFER and partial-known semantics.
4. Add an actual read-only portable callback descriptor and context-aware C binding to the existing role/runtime/RAM backend. Do not equate portable callbacks with a proven resident-ROM ABI.
5. Verify C11/C++17 host behavior and RV32IMAC/ILP32 relocatable C/C++ objects, direct-symbol closure, callback relocations and independent fixtures. Recheck existing modules as appropriate.
6. Back up changed R29 root files, publish exact manifested files to C:\Users\locky\Documents\projects\re-tsl9, rerun from that destination, and seal evidence/hashes. Preserve prior sealed rounds.

Read order and alias behavior are part of the contract: per-iteration state precedes payload read; count store precedes RX payload store; fresh checksum/length reads happen at their original sites. No full-span snapshot, invented connection gate, or eager buffer validation. Oversized raw32 lengths retain the original low16 loop condition and require a finite source/provider for bounded host tests; no invented target early rejection.

All tests use synthetic data and our own code. No network, original code execution/emulation, BLE/CAN/UART/Flash access or physical flashing. Boot/startup, ROM ABI, interrupt wiring, final linker/memory map and OTA compatibility remain unresolved; ET_REL objects are not a flashable BIN.
