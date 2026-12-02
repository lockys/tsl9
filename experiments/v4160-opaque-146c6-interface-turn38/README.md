# V4.1.60 `0x146c6..0x146e4` conditional interface

This note reads the actual static [formal source](../../src/native/receive/ota_dispatch_146ac.inc) and compares its instruction sequence and PCs with the earlier [0x146c6 successor survey](../v4160-opaque-146c6-successor-turn29/README.md). The interval is half-open: it starts at `0x146c6` and ends immediately before the call at `0x146e4`. The survey's bytes and PC assignments are prior static evidence, not a fresh decode or an oracle for this note. No reachability, function boundary, or successful return is assumed.

## Entry and instruction ledger

All registers are RV32 bit patterns. Conditional on entering `0x146c6`, let `S` be the **current** `sp`, and `A` the **current** `a0`. Let `W` be the word actually read at `S+68` at `0x146c6`, and `V` the word actually read at `S+72` at `0x146d6`. Address arithmetic is RV32 modulo 2^32. These are symbolic values, not observations; `V` is read after the first store. Effects below are conditional on sequential execution through each instruction without a fault or interruption.

| PC | Source instruction | Effect |
|---|---|---|
| 146c6 | `c.lwsp a5, 68(sp)` | read word `W` into `a5` |
| 146c8 | `slli a4, a0, 30` | `a4=(A << 30) mod 2^32` |
| 146cc | `c.srli a0, 2` | `a0=A >> 2`, logical |
| 146ce | `c.slli a5, 2` | `a5=(W << 2) mod 2^32` |
| 146d0 | `c.srli a5, 2` | `a5=W & 0x3fffffff` |
| 146d2 | `c.or a5, a4` | `a5=(W & 0x3fffffff) | ((A & 3) << 30)` |
| 146d4 | `c.swsp a5, 68(sp)` | write that `a5` word at `S+68` |
| 146d6 | `c.lwsp a5, 72(sp)` | read word `V` into `a5` |
| 146d8 | `andi a0, a0, 127` | `a0=(A >> 2) & 0x7f` |
| 146dc | `andi a5, a5, -128` | `a5=V & 0xffffff80` (sign-extended immediate) |
| 146e0 | `c.or a0, a5` | `a0=(V & 0xffffff80) | ((A >> 2) & 0x7f)` |
| 146e2 | `c.swsp a0, 72(sp)` | write that `a0` word at `S+72` |

Thus the first result replaces bits 31..30 of `W` with `A` bits 1..0; the second replaces bits 6..0 of `V` with `A` bits 8..2. Logical right shifts zero-fill; left shifts discard bits beyond bit 31. These are word accesses even though the compressed load/store instructions are two bytes long.

## Ordered memory and outputs

The explicit accesses are, in order: read four bytes at `S+68`, write four bytes at `S+68`, read four bytes at `S+72`, write four bytes at `S+72`. On the reference little-endian target, the lowest addressed byte holds bits 7..0 and the highest holds bits 31..24. The two four-byte ranges are adjacent, not overlapping, under the stated RV32 address arithmetic; the ordering still matters for external interference or device effects. No valid mapping, alignment, successful access, atomicity, or freedom from concurrent changes is established.

Immediately before `0x146e4`, if the interval completed, `sp=S`, `a4=(A & 3)<<30`, `a5=V & 0xffffff80`, and `a0=(V & 0xffffff80) | ((A >> 2) & 0x7f)`. The two stored word values are those in the ledger; later external changes are not excluded. All other registers, including `ra`, are unchanged **by these instructions**, not necessarily known. PC is `0x146e4`; the `jal` there is **not included**, so this note assigns neither its link nor callee effects.

Explicit data inputs are entry `a0`, entry `sp`, and the two words as actually read. The preceding source call at `0x146c2` targets `0xd472`, with encoded link `0x146c6` per the prior survey. It may not return, may change `sp`, `a0`, other registers and memory, or return elsewhere. Even if it returns here, neither `A`, `S`, `W`, nor `V` can be taken from pre-call values without an independent contract. Other entry paths are not excluded. Unchanged registers and wider machine state may matter downstream; this is not a complete downstream liveness or ABI claim.

## Portable C modeling limits

For a prospective mathematical C model, use unsigned values with at least 32 value bits, mask to 32 bits after left shifts, and ensure the **promoted** left operand is unsigned and sufficiently wide before shifting. For example, `(uint32_t)(((uintmax_t)(A & UINT32_C(3))) << 30)` is safe when the optional exact-width `uint32_t` exists; `uintmax_t` prevents a narrow unsigned operand from promoting to signed `int`. Use unsigned masks and logical shifts; do not rely on signed overflow or signed left shifts. C exact-width types and eight-bit bytes are not guaranteed on every implementation.

Sequence each load, computation and store in separate full expressions; do not rely on argument or operand evaluation order. A C frame object must have adequate bounds, provenance, permissions and no invalid pointer arithmetic. A typed word access additionally needs suitable alignment and effective type. Byte assembly requires explicit little-endian conversion and does not reproduce a single word transaction, fault behavior, atomicity or MMIO width. `volatile` alone is not atomicity or synchronization; C data races are undefined. Interference and device semantics require separate contracts. Ordinary C does not promise these registers, instruction encodings, stack layout, or bus-level ordering.

This is a static source/interface analysis, not a compiled C comparison, execution, simulation, hardware observation, or oracle result. No compiler, target, hardware, or unindexed analysis tool was used; no `src` or older experiment was edited.
