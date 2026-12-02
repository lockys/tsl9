# R42: RF initialization and complete producer/consumer primitives

Previous turn classification: progress. Fresh R41 final audit passed 239 product files, 143 analysis files and twelve native proof objects. The full original-hardware C/C++ runtime and OTA-compatible BIN remain the goal; this round is not completion.

1. Freeze the actual current product and six exact backups before edits.
2. Reconstruct six complete RF functions: 171C2..17216, 17216..1724A, 1724A..172C2, 172C2..1730E, 1730E..173BC and 173BC..1743A. These total 632B/213 instructions. Preserve post-RET branches, all I/S PC-relative references, four direct call/tail edges, original register contracts and opaque dynamic callbacks.
3. Prove each original RF state address against the observed initializer base 2000C79C and reference addend. Keep one unresolved layout symbol; do not allocate a guessed struct or assert ROM extent/units or a safe payload bound. The original initializer caller operand is268.
4. Use the retained R9 official-header/config-layout/contract evidence to distinguish declared RF descriptor fields and callback signatures from actual resident-ROM/hardware proof. No network refresh, service calls or target execution.
5. Genuine RED then GREEN C11/C++17 native object checks, including I-type and S-type relocation opcode/register/immediate fields. Expose original initializer173BC and producer1730E symbols; preserve all twelve earlier raw object hashes, 129 earlier physical function bodies, the two existing hidden aliases, vector mapping and readonly payloads.
6. Independently review initialization/event callbacks and producer/completion/retry scopes. Validate the thirteen-object ET_REL platform at the requested destination, preserve backups and earlier sealed packages, and seal actual delivery evidence.

The adjacent17176 function has a separate callback/tail dependency and is not included by address proximity. Its existing unresolved status remains explicit.

Offline only: no original/rebuilt target execution or emulation, network, UID/VIN processing, protected dispatch/secret instruction decoding or BLE/CAN/UART/Flash/hardware operations. 19736/935C identity chains, 13E6A/13EFC/13F00 and87C4/85E2 bodies stay excluded. V4.1.00 is not a V4.1.60 hardware dump; MCU/PCB/ROM/IRQ/RAM/stack, final link and OTA remain unverified. Pending hardware identification and full-runtime-versus-hybrid questions remain unanswered.
