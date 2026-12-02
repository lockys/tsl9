# OTA dispatcher continuation [0x149d4, 0x149ea)

Static instruction reconstruction from the existing `gatt_ingress_native.c` record: an unsigned byte is read at `s0`; zero branches to a call at 0xa6aa, nonzero calls 0xa664; each path jumps to 0x14098. This code shares the dispatcher's existing frame. Callee behavior and execution are not established. The next recorded instruction is at 0x149ea.

`src/native/receive/ota_dispatch_149d4.inc` was independently compiled in C and C++ with Android NDK 27.1 LLVM (`--target=riscv32-unknown-elf -march=rv32imac -mabi=ilp32 -ffreestanding -Os`) and linked with `--no-relax -Ttext=0x149d4`. Both 22-byte sections matched `[0x97e,0x994)` of the first range in `src/native/tx_candidate/full-image-payload.json`. The candidate builder now checks section, symbol and relocations, links at the original address, compares the 22 bytes against the carrier and substitutes the compiled fragment.

The 245-file source-only isolated build passed with Android NDK 27.1 LLVM. Both 76,800-byte candidates have SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`. Builder negative controls rejected a synthetic conditional-link failure and a mutation of `lbu a5, 0(s0)` to `lbu a5, 1(s0)` before candidate production; isolated inputs were restored.

The conditional full-payload link uses the original carrier, not the compiled fragment; the builder separately links, compares and substitutes it. The isolated source includes opaque original bytes, and the strict link leaves a resident ROM entry undefined. Static matching does not prove ROM/ABI assumptions, boot, OTA writes, BLE behavior, flashability or hardware safety; no hardware validation was performed. REA tools were not available in this session.
