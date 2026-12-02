# R30 independent GATT-write contract

The authority is the fixed Runtime BIN and canonical instructions. [evidence.json](evidence.json) records fresh r2 equality for the complete callback `[0x8b2e,0x8cfa)`153 instructions and only the necessary clock helper `[0x81b0,0x81ca)`11 instructions: **164 total**. `0x81ca` starts another helper, so it is excluded. Dispatch13E6A is an explicit provider; neither its body nor secret-constant instruction ranges were inspected. No original image execution/emulation, network, hardware operation or sensitive-value output occurred.

## Attribute gates and CCC delegation

The visible incoming registers are a0=connection identifier, a1=attribute pointer, a2=value pointer, a3=raw32 length; a4 remains an additional incoming scalar. Names and official prototype widths remain inferred. Original access order:

1. `0x8b2e`: LBU attribute+8; consume only bit5. If set, return scalar8 immediately.
2. `0x8b3a`: LBU attribute+0; if it is not2, return0.
3. `0x8b48`: LW attribute+4 into a6; `0x8b52`: LHU through that logical pointer.
4. If that halfword equals`0x2902`, load ROM-table slot324, set a5=1 and tail-jump at8B6A. Registers a0..a4 retain their incoming values; original a5 is replaced. Return the ROM324 scalar unchanged.
5. Otherwise `0x8b70`: LW through GP+36 (`0x20004024`) to another logical pointer; `0x8b72`: LHU that target. If unequal to the attribute UUID halfword, return0.
6. `0x8b7a`: LHU attribute+10, then `0x8b7e`: LHU GP+42 (`0x2000402a`). If unequal, return0.

Only after all non-CCC gates pass are parser/clock/value bytes touched. Do not preflight a complete attribute struct or full value span before these gates. A logical pointer is a backend memory identity; do not cast it to a host executable/data pointer. CCC bypasses service-handle/clock/parser gates. Do not add a new offset validation: the original passes incoming a4 to ROM324 and ignores it in the parser branch. The observed tailcall operands do not prove the physical ROM324 prototype or complete attribute-struct layout.

## Clock and timeout

After the attribute gates, s3/s4/s2 capture raw connection/value pointer/length. `0x8ba8` calls81B0. That helper calls ROM124 at81BA without preparing new argument registers, computes `low32(raw*10)>>4`, and returns it. A semantic zero-argument clock provider is an abstraction, not a physical ROM ABI proof.

ROM124 raw bit31 has no effect on this result: toggling it changes the multiplication by `10*2^31=5*2^32`, discarded by low32. The global consumed raw mask is therefore low31 (`0x7fffffff`); returned time has known zero top4 bits. Do not require an irrelevant raw bit31 to establish the full converted time. Value-dependent knowledge can be more precise, but must remain sound.

After the clock call, `0x8bb0` freshly LW previous timestamp from GP+168. Unsigned32 `now-previous` is compared with299. Only a result greater than299 performs SB0 to parser state at8BBE. Regardless of length, `0x8bc2` then SW the captured now value to GP+168. A length0 write still performs this clock/timeout/timestamp sequence. A clock provider may change previous timestamp or parser RAM; later loads are live. Do not replace the unsigned32 subtraction with signed, saturating or28-bit modular arithmetic.

## Parser RAM and loop registers

| Field | Address | Original width |
| --- | --- | --- |
| Received payload count | `0x20004092` (GP+146) | U16 |
| Expected payload length | `0x20004096` (GP+150) | U16 |
| Parser state | `0x200040a4` (GP+164) | U8 |
| Last clock | `0x200040a8` (GP+168) | U32 |
| Command | `0x200040ac` (GP+172) | U8 |
| Checksum sum | `0x200040ad` (GP+173) | U8 |
| RX payload base | `0x2000b9d8` | Byte array, up to index1039 in this function |

The input index s0 is full32 and increments at8C22. The loop condition at8BDC..8BE2 is **low16(s0)<raw32 length**; input address at8C06 is saved value address plus the full32 s0. For length<=65535 this finishes after that many bytes. For any raw length>65535, low16(s0) always satisfies the condition; the native loop cannot normally reach its return. Do not silently narrow length or replace this with `i<length` and claim normal completion. Safe analysis may stop through a bounded source/provider or an explicit interpretation/fuel boundary, preserving the established prefix; such a stop is not an original native length-rejection status.

Each iteration first LBU parser state at8C0A, then LBU the current input byte at8C0E. The state and byte are captured register values for that iteration. Subsequent stores/calls can change RAM or aliased input memory but cannot replace those captured values. Referenced future bytes remain live; do not snapshot the whole input buffer.

## State transitions and exact store order

All error/reset paths at8CF0 consume the current byte and set state0. A mismatching byte is not reprocessed as a new header. For example, `55 55 7f` does not treat the second55 as a fresh header start.

| Prior state | Behavior for captured byte b |
| --- | --- |
| 0 | If b=85, SBstate1 at8C1E; otherwise SBstate0 at8CF0. |
| 1 | If b=127, SBstate2 at8C34 then SBsum0 at8C38; otherwise reset0. |
| 2 | SBstate3 at8C44, SBcommand=b at8C48, then common checksum update. |
| 3 | SBstate4 at8C5E, SHexpected=(b<<8) at8C66, then common checksum update. |
| 4 | SHcount0 at8C70, freshly LHU expected at8C74, OR it with b, SHnew expected at8C7A; choose next state, then common checksum update. |
| 5 | LHUcount at8C9E; if count>1039 reset0 only. Otherwise increment/store count, store payload byte, reload expected length and advance as below. |
| 6 | Read sum/check current byte; on match dispatch as below, then reset0 after a returned provider. |
| Other | Reset0, consuming the current byte. |

The common checksum update freshly LBU sum at8C4C, adds the captured byte and SB low8 at8C52. Its read is after the preceding state/command/length/payload stores. Source knowledge must propagate soundly; unknown payload/checksum bits must not become fabricated known bits.

State4 uses OR, not replacement of only the low byte. A pre-existing low bit in expected length remains set. After storing expected:

- zero length selects state6 via8C80/8C8E;
- nonzero length<=1040 selects state5 via8C8C/8C8E;
- length>1040 selects state0 via8C94.

Even the oversized-length reset is followed by the common checksum addition. Count has already been zeroed and expected has already been stored; do not roll them back or clear unrelated command/sum fields.

For state5 with old count<=1039:

1. `0x8cb2`: SH low16(old count+1) to count.
2. `0x8cc0`: SB captured byte to RX[old count].
3. `0x8cc4`: freshly LHU expected length.
4. If new count>=expected, SBstate6 via8C80/8C8E; otherwise retain the prior state value.
5. Perform the common checksum update.

The guard rejects old count1040; count1039 is allowed and writes RX[1039], then count1040. A guard reset leaves count, RX and sum unchanged. No new expected-length validity check is made in state5. Preserve live expected reload after count/payload writes.

## Checksum success and explicit dispatch provider

State6 freshly LBU sum at8CD2 and compares it with the captured input byte. If equal:

1. `0x8cda`: freshly LHU expected length.
2. Prepare a2=`0x2000b9d8`.
3. `0x8ce6`: freshly LBU command.
4. `0x8cea`: restore saved raw connection identifier to a0.
5. `0x8cec`: call provider identity13E6A with connection/command/RX-address/length.

The checksum byte is not added to sum. After a returned provider,8CF0 resets state0 and the loop continues. On HALT/TRANSFER, do not perform that reset or consume later bytes. The provider may change authoritative RAM or future source bytes; subsequent original reads observe those changes, while the saved input descriptor/base/index/length registers remain captured. Multiple frames in one callback share the one initial clock update; do not fetch a new clock after every frame.

13E6A's body and authentication/secret constants are outside this review. Tests must supply a synthetic, explicitly scoped provider. No original dispatch body, secret extraction or third-party service access is authorized by this reconstructed call boundary.

## Returned scalar and alias examples

The attribute bit5 path returns8; gate rejections return0; the CCC tailcall returns the ROM324 scalar. Every normally completed parser loop returns0, ignoring the dispatch scalar. Raw lengths>65535 cannot be claimed to complete normally from these instructions.

Useful independent alias cases include:

- Begin in state2 with input pointing at the parser-state byte itself. The captured input is2; state becomes3, command becomes2 and sum adds2. Re-reading input after changing state would incorrectly use3.
- Let a payload store overlap a later input byte. The later iteration must see the updated RAM, while the current captured byte remains unchanged.
- A write provider changes expected length after count/RX stores; the following8CC4 load must use the new length.
- A dispatch provider changes parser state and future bytes. Returned dispatch is followed by the original unconditional state0 store; failed dispatch leaves its actual prefix and omits that store.

Physical ROM124/324 prototypes, attribute layout, callback width/maximum-length guarantees, target RAM mapping, interrupt behavior and native callback binding remain unconfirmed. C/C++ host tests and RV32 object compilation cannot by themselves establish boot/stack/IRQ/image/OTA compatibility or a flashable BIN.
