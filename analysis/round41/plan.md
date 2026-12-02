# R41: BLE service initialization and RTC startup

Previous turn: progress. R40 was freshly audited: 234 product files, 88 analysis files, eight native objects, unchanged fixed input hashes. Goal remains the full original-hardware C/C++ runtime and OTA-compatible BIN; this round is not completion.

1. Freeze current product identities and ten exact backups before changes, including the two existing unit verifiers that must recognize the new hidden aliases.
2. Reconstruct full 0x12388..0x124D0 service initializer (112 instructions, 328 bytes). Keep 0x11844 and 0x112BE as opaque callback-address dependencies; do not enter their bodies. Preserve all 17 fresh ROM calls, stack lanes, three original RAM pointer identities, five relocatable address pairs and full scalar return.
3. Close 0x1986A RTC startup through its actual initialization helpers. First prove complete boundaries, branches, calls and address roles. Do not inspect callback 0x196B0, identity chains, protected dispatcher or secret instruction constants.
4. Share already reconstructed 0x18E96 and 0x18FC6 through hidden internal aliases to the existing bodies, without duplicate code or guessed addresses. Audit old function bytes and new alias binding separately; changed container hashes are not unchanged artifacts.
5. Genuine RED then GREEN C11/C++17 static object verification. Preserve original widths, symbolic calls/address references, opaque ROM ABI, fresh MMIO access and unbounded waits. Do not invent RAM allocations or dummy callees.
6. Independently review service and RTC scopes. Integrate native ET_REL platform, validate at the requested product destination, seal evidence and backups, then audit actual copied files.

Offline only: no original or reconstructed target execution/emulation, network, UID/VIN processing, BLE/CAN/UART/Flash or hardware operations. Existing V4.1.00 artifact is not a V4.1.60 hardware dump. Actual MCU/ROM/RAM/IRQ/stack, final link and OTA evidence remain required. Pending hardware and full-runtime-versus-hybrid questions remain unanswered.
