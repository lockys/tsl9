# R28 independent builder review

The selected Runtime `8CFA` builder matches the independently reviewed 96 original instructions within the tested provider contracts. The final synthetic C and C++ tests each pass **9 groups /3624 checks /0 failures**. There is no unresolved finding within this builder scope. This does not establish physical ROM behavior, a linked Runtime image or Bluetooth OTA acceptance.

## Authority and evidence

The complete original function is `[0x8cfa,0x8e12)`. Fresh r2 `addr/size/bytes/opcode/type` for every instruction matches the fixed canonical JSON and original BIN bytes. The input and tool guards remain unchanged in [evidence.json](evidence.json). [contract.md](contract.md) records the original sites, addresses, widths, selection conditions, scalar snapshots, alias order and remaining ABI limitations. Delivered R27 host source was read for integration context only and was not used as the original instruction oracle.

The independently compiled initial stub RED was 8 groups /359 checks /134 failures; its exact earlier source/test/verifier/compiler/executable hashes remain in [red-receipt.json](red-receipt.json). Final tests subsequently add cases and check sound partial checksum knowledge. That historical RED is not presented as the final test revision.

## Independent behavior checks

- Oversized unsigned raw32 length returns the input handle before RAM/source/query access; 1039 is accepted and1040 rejected. Raw32 high handle bits are preserved, and command consumes only low8 in the frame/checksum.
- Slot0 rejection observes a fresh slot1 handle; first-only-slot1 selection works. A rejected query's raw scalar is returned unchanged; accepted transmission returns the ROM80 scalar and its exact known mask. Partial knowledge may prove inequality, while ambiguous equality stops at the consuming branch site.
- The borrowed view descriptor is captured before query callbacks, while referenced source bytes stay live. Exact header store order/width and forward per-byte mapped/borrowed overlap behavior match the instruction sequence.
- Short borrowed spans stop only when the unavailable source byte is reached, after the header and prior payload bytes. Two, four and256 possible checksum inputs were independently enumerated for partial-known examples; no claimed known output bit contradicts an allowed input.
- Descriptor metadata is written after checksum, and the task byte is read afterward. Each header/payload/checksum/metadata write, query and post HALT/TRANSFER path preserves its established prefix and stops subsequent effects. Transfer remains sticky at the public API boundary.

These are own-code synthetic host tests. No original BIN was executed, emulated or sent to an external service; no BLE/CAN/UART/Flash/hardware operation was performed.

## Native object verification

Both builds compile the same `ble_transport.c` alone with rv32imac/ilp32, `-ffreestanding -fno-builtin -mno-relax -Wall -Wextra -Werror`. The module includes `bt_events`; only its compile/link independence, not event behavior, is covered by this builder review. Both objects are ELF32 little endian RISC-V ET_REL, entry0, flags1, with global C ABI exports `bt_init`, `bt_build`, `bt_events`. Independent ELF parsing and llvm-readelf show **0 undefined symbols /0 writable allocated sections /0 relocations**.

| Language | Bytes | SHA256 |
| --- | --- | --- |
| C | 4932 | `f72e15a10cf6ce2775f84d613019209e44f74cf29777cf0ba1192c7fa6c7b7b0` |
| C++ | 5180 | `2f93c8c11b4476570dda8f1cefabae0ac3c8b1872c6358e49dfc917e887d7cd6` |

Source `ble_transport.c` SHA256: `407fb1dcc2c18dbc09096b336f8e742fedab188080b65ea55afb1d893d3557b2`.

Header `ble_transport.h` SHA256: `97d3bb5e783bb841531655e491ae08289db13a01ad0d0656d36b6561aedce97b`.

Exact commands/flags, source/tool guards and current executable/object identities are in [final-receipts.json](final-receipts.json). A successful freestanding ET_REL build supplies no proof of actual queue mapping, linked executable placement, ROM316/80 calling convention, interrupt behavior, boot/startup/stack compatibility, callback binding or update-container acceptance. No flashable BIN is claimed.
