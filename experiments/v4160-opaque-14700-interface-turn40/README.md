# 0x14700 interface: bounded static analysis

## Evidence and boundary

The actual reference is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`). With the established image mapping `file offset = PC - 0x8000`, the bytes for `[0x14700, 0x1471a)` are `1375f50793177500264571771307f707798d5d8daac4efb05f97`. The instruction interpretation below is also visible in the existing `experiments/v4160-opaque-control-flow-survey/report.json`.

The formal source `src/native/receive/ota_dispatch_146e8.inc` (SHA-256 `81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3`) contains the corresponding assembly after its call to `tsl9_dispatch22_leaf_d4e0`. Its labels, section, named callees and function boundaries are **reconstructions**, not independent evidence of a function or interface boundary at 0x14700. The reference's preceding JAL at 0x146fc targets 0xd4e0 and writes link 0x14700. This analysis starts at that link address, conditional on control actually reaching it; neither return from 0xd4e0 nor its argument, return value, clobbers, or memory effects are established here. In particular, the value in a0 at 0x14700 is an unknown entry value, not a proven return contract.

## Ordered instruction and access ledger

`R` and `W` refer to architectural register reads and writes, in instruction order. Memory addresses are modulo 2^32. `M32[A]` is the word read at address A at the indicated instant; successful ordinary memory accesses are assumed for the dataflow, not proven. Raw bytes are in image order.

| PC | Bytes | Instruction | Ordered access/effect |
|---|---|---|---|
| 14700 | `1375f507` | `andi a0, a0, 127` | R a0; W a0 = a0 & 0x7f |
| 14704 | `93177500` | `slli a5, a0, 7` | R a0; W a5 = a0 << 7 |
| 14708 | `2645` | `c.lwsp a0, 72(sp)` | R sp; read 32-bit word at sp+72; W a0 |
| 1470a | `7177` | `c.lui a4, 0xffffc` | W a4 = 0xffffc000 |
| 1470c | `1307f707` | `addi a4, a4, 127` | R a4; W a4 = 0xffffc07f |
| 14710 | `798d` | `c.and a0, a4` | R a0, a4; W a0 = a0 & a4 |
| 14712 | `5d8d` | `c.or a0, a5` | R a0, a5; W a0 = a0 OR a5 |
| 14714 | `aac4` | `c.swsp a0, 72(sp)` | R sp, a0; write 32-bit word at sp+72 |
| 14716 | `efb05f97` | `jal ra, 0x1008a` | W ra = 0x1471a; transfer PC to 0x1008a |

There are **no byte loads or stores** in this window; the sole memory operations are the ordered 32-bit load and store at the same effective address. The table does not imply any ordering between register operands within one instruction. The initial live-ins used here are a0, sp, and the word at sp+72; a4, a5 and the old ra are overwritten before use. Modified registers through the JAL are a0, a4, a5 and ra; sp is read but not changed. No other register or memory effects are attributed to this window.

## Bit-level interface

Let `X` be the 32-bit a0 at entry, `A = (sp + 72) mod 2^32`, and `W = M32[A]` as loaded at 0x14708. On the successful straight-line path, the stored word and a0 immediately before JAL are

```text
Y = (W & 0xffffc07f) | ((X & 0x7f) << 7)
```

Thus Y[6:0] = W[6:0], Y[13:7] = X[6:0], and Y[31:14] = W[31:14]. X[31:7] is discarded. At the transfer, a5 = `(X & 0x7f) << 7`, a4 = `0xffffc07f`, a0 = Y, and ra = 0x1471a. These are machine-state observations at the call, **not** a claim about 0x1008a's ABI, arguments, return or effects. The word at sp+68 previously written before the call to 0xd4e0 is distinct from sp+72 as a four-byte range under the normal RV32 modular-address interpretation; its contents and possible modification by 0xd4e0 are not inferred.

The first control transfer **starting at 0x14700** is the unconditional JAL at 0x14716, not a conditional branch. It stops this ledger: no claim is made about reaching 0x1471a, later conditional branches, exceptions, interrupts, or the callee. The earlier JAL at 0x146fc is outside the window.

## Representation and assumptions

RV32 register operations and effective-address addition use 32-bit bit patterns with modulo-2^32 results; `slli` here shifts by the fixed count 7. The source's instructions are not a C expression. A proposed C translation would need explicit unsigned-width choices: integer promotions and signed left shifts/overflow can differ from RV32 wraparound, and pointer arithmetic, alignment, object bounds and effective-type rules introduce additional constraints. This note makes **no C equivalence claim**.

The bit ranges above describe a 32-bit loaded/stored value, independent of byte naming. If normal little-endian data memory is assumed, bytes at A through A+3 carry bits [7:0], [15:8], [23:16], [31:24], respectively; no byte access or data-memory endianness check is established by this instruction sequence itself. Instruction bytes above are recorded in reference image order. The equation assumes that the load and store complete, refer to the same ordinary memory, and that no intervening external agent or side-effecting MMIO changes its semantics. Aliases to that address observe the store; no blanket non-alias assumption is justified, and no earlier callee memory state is assumed.

## Verification

Offline, read the full reference and formal source, computed the SHA-256 digests above, extracted the 26 bytes at offsets `[0xc700, 0xc71a)`, and compared the instruction sequence against the existing survey and source fragment. No target, compiler, hardware, or unindexed executable was used; this is static analysis, not execution or proof of equivalence.
