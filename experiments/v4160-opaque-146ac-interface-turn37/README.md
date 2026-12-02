# V4.1.60 `0x146ac..0x146c2` conditional interface

This is an independent reading of the actual formal source [`src/native/receive/ota_dispatch_146ac.inc`](../../src/native/receive/ota_dispatch_146ac.inc), not of a copied source snapshot. PC labels and instruction encodings are cross-checked against the existing [reference listing](../../analysis/v4160-gatt-ingress-2026-10-21/native/src/gatt_ingress_native.c). The interval includes the four-byte call **starting** at `0x146c2`, ending at `0x146c6`; it excludes its callee and subsequent instructions. Source text, reference listing, and previously decoded BIN evidence are distinct; agreement is not a build or execution proof.

## Instruction and state ledger

RV32 registers and arithmetic are 32 bits. Let `S` be `sp` on entry at 0x146ac, `A` the incoming `a0` bit pattern, and `W` the word actually read at S+68 at 0x146b4. They are symbolic, not assumed values. The table is in execution order, conditional on reaching each instruction without a fault or other interruption.

| PC | Formal source instruction | Effect / reference encoding |
|---|---|---|
| 146ac | `andi a0, a0, 1023` | `a0=A & 0x3ff`; `0x3ff57513` |
| 146b0 | `slli a5, a0, 18` | `a5=(A & 0x3ff)<<18`; `0x01251793` |
| 146b4 | `c.lwsp a0, 68(sp)` | read 32-bit W from S+68; `0x4516` |
| 146b6 | `lui a4, 0xf0040` | `a4=0xf0040000`; `0xf0040737` |
| 146ba | `c.addi a4, -1` | `a4=0xf003ffff`; `0x177d` |
| 146bc | `c.and a0, a4` | `a0=W & 0xf003ffff`; `0x8d79` |
| 146be | `c.or a0, a5` | `a0=(W & 0xf003ffff) | a5`; `0x8d5d` |
| 146c0 | `c.swsp a0, 68(sp)` | store a0 as a 32-bit word at S+68; `0xc2aa` |
| 146c2 | `jal ra, tsl9_dispatch21_leaf_d472` | reference relocation to `0xd472`; `ra=0x146c6`, transfer; `0xdb1f80ef` |

The mask replaces bits 18..27 of W with the low ten bits of A; all other bits are preserved by the explicit instructions. The load and store are **word** operations despite their 16-bit compressed instruction encodings. There is no halfword data load/store in this interval. `lw` on RV32 supplies the complete 32-bit bit pattern; signed versus unsigned interpretation does not change those bits. A hypothetical `lh` would sign-extend and `lhu` zero-extend, but neither occurs here; the store writes the low 32 bits, without signedness. The instruction at 0x146c2 is a call, not another stack access.

## Ordered memory and boundary registers

The complete explicit stack-access sequence before transfer is: (1) read four bytes `[S+68,S+71]` at 0x146b4, then (2) write four bytes to exactly the same range at 0x146c0. The accesses overlap completely. On the reference little-endian target the lowest-addressed byte contains bits 0..7. This does not establish a valid address, alignment, atomicity, absence of faults, or absence of intervening external changes. The call may itself access stack or arbitrary reachable memory; its effects are not part of this two-access list and are unknown.

Explicit live inputs are `a0`, `sp`, and the memory read at S+68. Immediately before the call, `sp=S`, `a5=(A & 0x3ff)<<18`, `a4=0xf003ffff`, and `a0=(W & 0xf003ffff) | a5`; other registers have not been changed by this interval. At callee entry, `ra=0x146c6` and PC is `0xd472`. Other unchanged registers and machine state may be implicit callee inputs, not proven dead. After the call, return, `a0`, other clobbers and memory are unknown; the callee may not return. No ABI preservation or downstream liveness is established here.

## Preconditions and C translation limits

The predecessor [0x1467a interface](../v4160-opaque-1467a-c-interface-turn36/README.md) describes a pre-call write to the same S+68 slot followed by a call to `0xd4ea` at 0x146a8. Reaching this interval via that edge requires that call to return to 0x146ac with a usable stack/frame. Its return `a0`, `sp`, memory effects, and other registers are not established: in particular neither the prior stored word nor any earlier `a0` may be propagated across it without a separate callee/environment contract. Other incoming edges and reachability are not ruled out. The stated equations use values at this interval's own entry and its actual load, not presumed predecessor values.

A prospective C model must explicitly sequence the word read, calculation, word store and external call; unspecified evaluation order of function arguments or unsequenced operands cannot provide that order. Use exact-width unsigned types, 8-bit bytes, and cast to a sufficiently wide unsigned type **before** shifting; integer promotions on narrow types and signed overflow/left shifts are not portable substitutes for RV32 bit operations. Use unsigned masks, e.g. `UINT32_C(0xf003ffff)`. Exact-width typedefs are optional in C.

A frame pointer must refer to a live object covering offsets 68..71 with valid provenance, permissions and no address wrap; a typed `uint32_t` access additionally needs alignment and a compatible effective type. Byte assembly needs explicit little-endian conversion and does not preserve a single word transaction, fault behavior, atomicity or MMIO access width. Determine `volatile` and implementation-specific device semantics independently; volatile alone does not provide atomicity, synchronization or a concurrency protocol, and C data races are undefined. An external call can alias and change the frame. A normal C function does not guarantee the original registers, `ra`, stack layout, instruction widths, call convention, or exact access order at the machine/bus level. A verified ABI bridge, complete live-state and callee contracts, CFG/reachability, storage and interference assumptions are prerequisites for integration, not conclusions of this note.

## Comparison and limits

Independently transcribing the formal instructions and reading the reference listing yields the same PCs, encodings, operations and call target reported by the prior BIN-only [successor survey](../v4160-opaque-146ac-successor-turn28/README.md). The separate [memory audit](../v4160-opaque-146ac-memory-turn29/README.md) likewise reports exactly the ordered word read and write at S+68; its source snapshot is not the actual source read above. These are comparisons of static records, not independent fresh BIN decoding, a proof of reachability, or equivalence of compiled C.

No compilation, target execution, simulation, hardware access, or unindexed analysis tool was used. No values were assumed for the return from either external call. This note changes no `src` or older experiment files.
