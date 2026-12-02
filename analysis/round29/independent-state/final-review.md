# R29 independent state review

The selected state callback and helpers pass independently derived C and C++ tests, each **8 groups /925 checks /0 failures**. No unresolved finding remains within this state/flag/registration review scope. Physical ROM ABI, official callback-table layout, linked placement and hardware/OTA compatibility remain unverified.

## Exact original scope

| Original range | Purpose | Instructions |
| --- | --- | --- |
| `[0x8a3c,0x8b2e)` | Complete selected state body | 83 |
| `[0x85c0,0x85e2)` | Complete typed-byte flag helper | 12 |
| `[0x13c22,0x13cac)` | Complete auth-slot registration helper | 47 |
| Main body and necessary callees | Subtotal | **142** |
| `[0x8a22,0x8a3c)` | Additional ROM420 table-registration operands only | 8 |
| All reviewed instruction ranges | Total including extra caller | **150** |

[evidence.json](evidence.json) records all four ranges separately. Fresh r2 addr/size/bytes/opcode/type agrees instruction-by-instruction with canonical disassembly and actual fixed-BIN bytes. A second fresh audit after testing matched the same evidence. The12 observed bytes at19A78 are `[8A3C,0,8778]`;12 is the inspected span, not a proven complete struct size. The additional caller computes a2=19A78, sets a1=0 and calls ROM420. Neither that block nor the observed words prove a vendor callback prototype or permit substituting `bt_events` for8778.

The detailed original access/store order, returned scalars and ABI limits are in [contract.md](contract.md). Delivered R28 source was read only for integration context; it was not the original instruction oracle.

## Independent tests and typed ownership

The tests compile only `ble_lifecycle.c` and our independent fixture, without the original images or the host bridge. They cover raw32 state/mode/handle gates, short-source late failures, both assignment slots and full-slot ROM380, post-mutated task/handle loads, ROM216-mutated capacity checks, exact U16=247 and U8 flag objects, live release-source re-reads, helper store order, returned scalar/known masks and each relevant provider/write HALT/TRANSFER prefix.

The typed requests point to distinct real caller-owned `uint8_t` and `uint16_t` objects with corresponding masks. Pointer arguments remain logical unknown scalars rather than invented native SP values. The saved diagnostic request points to that owned storage after a call returns; providers borrow it synchronously. These facts do not prove the original native stack layout or resident-ROM prototype.

Two alias counterexamples passed: clearing the Runtime handle can itself change the source's second halfword read, and clearing an aliased auth handle can change source memory after the return register was already loaded. The implementation preserves the correct returned register value and exact RAM prefix in both cases. It also preserves the original absence of an added `0xfffe` validity guard in the state paths.

## Compiled RED provenance

Before the parent replaced the product stub, the stub and three required headers were copied byte-for-byte into `red-input/src`, with each destination SHA checked against its source at copy time. See [red-input-manifest.json](red-input-manifest.json). The initial independent C/C++ RED was7 groups /566 checks /83 failures; the expanded current fixture against the same archived stub was8 /616 /89. Both were actual compiled executables under `/W4 /WX`, not compile-error or hypothetical RED results. Receipts are [red-receipt-c.json](red-receipt-c.json), [red-receipt-cpp.json](red-receipt-cpp.json) and [expanded-red-receipts.json](expanded-red-receipts.json).

The archived RED is reproducible with this directory's `verify.ps1 -SourceRoot <this-directory>/red-input` and optional `-Cpp`. Final green builds use the current product-stage source. [final-receipts.json](final-receipts.json) contains all four final host/native runs with exact source, verifier, compiler, executable and object hashes.

## Native compilation

Both standalone module builds use rv32imac/ilp32, `-ffreestanding -fno-builtin -mno-relax -Wall -Wextra -Werror`. Both are ELF32 little endian RISC-V ET_REL, entry0, flags1, with five C ABI exports: `bl_init`, `bl_advertise`, `bl_registration`, `bl_state`, `bl_parameters`. Independent ELF parsing and llvm-readelf show **0 undefined symbols /0 writable allocated sections /0 relocations**. `bl_parameters` is compiled here but its behavior is outside this independent state-fixture scope.

| Language | Object bytes | SHA256 |
| --- | --- | --- |
| C | 4268 | `0c675099919e24b1e7294cf05c1cb652878e6263b7d9e89e3f34329f711ede7a` |
| C++ | 4560 | `079768a30550e6204d611ee35ed0bc467923648ac741c3071db525bfc0fcdf54` |

Current `ble_lifecycle.c` SHA256: `c1762f8e0b94131d1bb8fec748fee4b8e52258b853d4d05c084a65aa9c032798`.

Current header SHA256: `0f65cb330f62ef460f738d1a74be3f54d576690816f41de94fa519fa30300e1b`.

No original BIN was executed or emulated, no external upload/network was performed, and no BLE/CAN/UART/Flash/hardware operation occurred. ET_REL success and synthetic provider tests do not establish actual ROM behavior, official table shape, IRQ/stack/boot compatibility, a linked Runtime image, or Bluetooth OTA acceptance. No flashable BIN is claimed.
