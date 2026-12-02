# R28 independent Runtime 8CFA builder contract

Source authority is the fixed Runtime BIN, not the existing host implementation. The selected complete function is `[0x8cfa,0x8e12)`, 96 instructions. `0x8e12` begins the disconnect callback. [evidence.json](evidence.json) records fresh r2/BIN/canonical equality for every selected instruction, tool and input hashes, and unchanged guards. Original images were not executed or emulated; no network or hardware was used.

The delivered R27 `ram_bridge.c::native_reply_builder` is a candidate integration model examined for routing/ownership context. It is not an instruction oracle, and its ignored tailcall scalar must not be mistaken for proof that the original returns a fixed zero or no value.

## Inputs, snapshots and early exit

The native register inputs are a0=handle, a1=command, a2=source address, a3=payload length. Length is an unsigned full-width 32-bit value. `0x8cfe` returns immediately when length is greater than1039; 1039 is allowed, 1040 is rejected before any RAM load, query, source read or destination write. The early return leaves a0 equal to the input handle.

The slot0 handle is loaded at `0x8d0e`, then s2/s0/s1/s3 save the handle/length/source/command. These saved scalar values survive query calls. Later changes to RAM or to a caller-owned request object are not permission to re-read and replace the original native register snapshots. Handle matching compares the full 32-bit input handle against a zero-extended slot halfword; do not narrow the input handle to16 bits before comparison. For example, raw handle `0x00012233` must not match a slot containing `0x2233`.

Command contributes only its low8 bits to the stored command byte and low8 checksum. Source is not dereferenced on an oversized-length exit, on a no-selected-slot exit, or when accepted length is zero. Preserve these consumption boundaries rather than rejecting a missing/short source view before the original function would read it.

## Slot selection and ROM boundaries

| Item | Slot0 | Slot1 |
| --- | --- | --- |
| Handle halfword | `0x2000409e`, read site8D0E | `0x200040a2`, read site8D3A |
| Query callsite | 8D32 | 8D58 |
| ROM-table byte offset | 316 | 316 |
| Query prepared registers | a0=saved/input handle; a1=`0x20004088` | a0=saved handle; a1=`0x20004088` |
| Queue descriptor | `0x2000b18c` | `0x2000b5b2` |
| Frame base | descriptor+6 | descriptor+6 |
| Task byte | `0x2000409c` | `0x200040a0` |

A slot is queried only if its handle equals the full input handle and is not `0xfffe`. ROM316 accepts only a full-width return value exactly equal to1. A rejected slot0 query falls through to a fresh slot1 handle load; query side effects may change slot1. An accepted slot0 does not inspect or query slot1. If slot1 is queried, a0 is restored from the saved input handle, not retained from a rejected slot0 query result.

The query call instructions visibly prepare a0/a1. They do not prove a physical ROM prototype, register-clobber policy, actual function identity, concurrency guarantees, or behavior of otherwise incidental argument registers. A semantic two-argument provider is a declared abstraction until the real ROM ABI is proven.

## Queue addresses and exact stores

The descriptor address is `D=0x2000b18c + slot*1062`; frame `F=D+6`. The derived base comes from original AUIPC/addi at8D7A/8D7E, not a guessed native buffer allocation. Header stores occur before the first source LBU and in this order:

1. `0x8d90`: halfword `0x7f55` to F+0, little endian.
2. `0x8d94`: byte low8(length) to F+4.
3. `0x8d9e`: byte low8(length>>8) to F+3.
4. `0x8da4`: byte low8(command) to F+2.

Initial checksum is low8(command + low8(length) + (length>>8)). For each index i from0 to length-1:

1. `0x8dfa`: read one source byte from the saved source address plus i (32-bit address arithmetic).
2. `0x8e04`: add that byte to the checksum register.
3. `0x8e06`: store that same byte to F+5+i.
4. `0x8e0a`: truncate checksum to low8 before the next iteration.

This is forward, byte-at-a-time copying after the header stores. Do not pre-snapshot, memcpy or memmove the whole source. Source may alias the frame, descriptor or another mapped RAM region. A missing/unavailable source byte i must preserve the header and bytes0..i-1 already copied. A model may carry per-bit unknown source knowledge into destination knowledge and a conservative checksum mask; it must not label uncertain payload/checksum values fully known.

After all source bytes:

1. `0x8dba`: write the checksum byte to F+5+length.
2. `0x8dd6`: write halfword length+6 to D+2.
3. `0x8dda`: write halfword zero to D+4.
4. `0x8dee`: freshly read the selected task byte from `0x2000409c + slot*4`.
5. `0x8df4`: tail jump through ROM-table slot80 with a0=zero-extended task byte and a1=1.

The last task read must remain live after both descriptor writes. Do not claim a fully committed queue descriptor before both metadata stores complete. A failed task read or post call happens after frame and descriptor writes and must preserve that prefix. HALT/TRANSFER are interpretation/provider outcomes, not rollback instructions in the original function.

## Concrete alias counterexamples

- Set source=F+4 and length3. The freshly written header length-low byte is3. Byte0 reads3 and writes F+5; byte1 then reads the new F+5=3 and writes F+6; byte2 reads the new F+6=3. Payload must be `[3,3,3]`. A source snapshot or memmove produces a different result when old F+5/F+6 differ.
- Set source=F+2, length3. The source reads the command/header bytes as updated by the four initial stores, not their pre-call values.
- Provide a view with only two readable bytes but request length3. If selection succeeds, retain all header writes and the first two payload writes, then stop at source-read site8DFA for index2. Do not reject the entire view before header construction.
- A query callback may modify a source RAM byte before construction; subsequent source LBU observes it. It may modify slot1 before slot0 rejection; slot1's selection observes the new handle. It must not replace saved command/length/source registers.

## Return scalar and flow

| Returned path | Original a0 |
| --- | --- |
| Length>1039 | Original input handle |
| No query was made and no slot accepted | Original input handle |
| One or more queries rejected and no slot accepted | Most recent ROM316 scalar result |
| A slot accepted and ROM80 returned | ROM80 tailcall scalar result |

The original does not normalize these values to a Boolean or constant zero. Unknown/provider return metadata must remain unknown where it has not been established. On HALT/TRANSFER, later reads/writes/calls must not run; any already-established RAM/output prefix remains. Sticky transfer/re-entry behavior is a model API contract, not proof of a physical non-returning ROM implementation.

## Independent test plan when the native API is available

Use only synthetic RAM and typed borrowed buffers. Cover maximum/rejected raw32 length and raw32 high-handle mismatch, both slot query paths and fresh slot1 reads, immutable input scalar snapshots across callbacks, exact header store order/width, forward aliases, late bounded-source failure, unknown payload masks/checksum, task reads after metadata, query/post scalar returns, and each read/write/call HALT/TRANSFER prefix. Build the reconstructed source alone in C/C++ and inspect RV32 ET_REL exports/relocations/undefined symbols. No original image execution, emulator, BLE, CAN, UART, Flash or physical-ROM call is part of these tests.

The physical queue layout, ROM implementations, calling convention, interrupt behavior and final linked-image/OTA compatibility remain unconfirmed native gates. This review cannot establish a flashable BIN.
