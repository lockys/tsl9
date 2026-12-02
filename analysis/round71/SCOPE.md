# R71 scope: original callback AEEC supplied by the known initializer AF18

R70's verified current initializer graph still contains the HI23 at0xAF44→tsl9_runtime_unported_aeec. The retained original caller0xAF18..0xAF66 passes this address to a resident ROM slot (0x40080), preserves the returned byte, and later tail-calls another resident slot. This establishes a necessary address obligation, not actual callback execution or a known ROM prototype.

Admit only executable instructions beginning0xAEEC, bounded strictly before the already retained next function0xAF18. Use retained canonical RV32 disassembly metadata to prove reachable contiguous extent, verify each admitted code byte against the fixed V4.1.00 payload, and decode that bounded code again with the already installed r2. Stop at inconsistent control flow, a boundary crossing or embedded/unknown data. No new data window, UID, activation/calibration value, ROM body or protected opaque function is admitted.

Implement only the proven callback code in the existing C/C++ feature-init module, preserving its entire current source prefix and all previous code/RO. No new provider values, success stub, assumed ROM return, new target execution or relaxed unresolved-symbol setting. Any new dependencies remain explicit UND unless separately proved already defined. Re-evaluate baseline platform, code-only layout and separate R70 memory layer against actual new objects; do not assume the R70 identity/counts remain valid after adding code.

Only local static compiler/linker/metadata and existing host integer fixtures. No network/API/upload, BLE/CAN/UART/SPI/Flash, target execution/emulation or hardware activity. No final executable/BIN; original MCU/ROM/BOOT/stack/IRQ/final placement and original OTA gates remain unproved.
