# V4.1.60 `0x1467a..0x146a8`: static C-interface notes

Scope: independent reading of [`ota_dispatch_1467a.inc`](../../src/native/receive/ota_dispatch_1467a.inc), with instruction addresses and branch/call relocations cross-checked against the existing [reference listing](../../analysis/v4160-gatt-ingress-2026-10-21/native/src/gatt_ingress_native.c). The end address denotes the **start** of the four-byte `jal`; the continuation is `0x146ac`. This is a conditional interface description, not an equivalence assertion. No target, hardware, runtime, compiler, or unindexed tool was used.

## Instruction-level derivation

All offsets below are decimal bytes from entry `sp = S`; words and registers are 32-bit. Reads are zero-extending bytes unless noted.

| PC | Instruction / effect |
|---|---|
| 1467a | `lbu a3,38(sp)` → B |
| 1467e | `li a4,8` |
| 14680 | `li a5,1` |
| 14682 | `bne a3,a4,14696` |
| 14686 | `lbu a5,45(sp)` → H, only B=8 |
| 1468a | `lbu a4,44(sp)` → L, only B=8 |
| 1468e,14690,14692 | `a5 = ((H << 8) | L) & 0x3ff` |
| 14696 | `lw a4,68(sp)` → W |
| 14698,1469c | `a3 = 0xfffc0000 + 0xff = 0xfffc00ff` |
| 146a0,146a2,146a4 | `a4 = W & 0xfffc00ff`; `a5 = (a5 << 8) | a4` |
| 146a6 | `sw a5,68(sp)` |
| 146a8 | `jal ra,0xd4ea`; link `ra=0x146ac` |

Thus the actual branch input is **the byte at S+38**, not a register supplied externally. For B=8 define `P = ((H << 8) | L) & 0x3ff`; otherwise P=1. In both paths, the pre-call stored word is `(W & 0xfffc00ff) | (P << 8)`: bits 8..17 are replaced, bits 0..7 and 18..31 preserved. The calculation is 32-bit; the branch is not shown to be unreachable.

## Ordered memory and overlap

Explicit fragment accesses, assuming normal completion and no asynchronous interference:

* Both paths: read byte `[S+38]` first.
* B=8 only: read `[S+45]`, then `[S+44]`; neither read occurs on B≠8.
* Both: read the **four-byte** word `[S+68,S+71]`, then write the four-byte result to exactly that same range, then enter the call. The word read and write completely overlap; the byte reads are disjoint from that word and from one another, provided address arithmetic does not wrap. No other explicit fragment memory access precedes the call.
* The call may read or write any reachable memory, including these locations, and may have other observable effects or not return. No post-call memory value follows from the pre-call store without a callee/environment contract. Volatile/MMIO, faults, concurrent modification, and interrupt effects are not resolved by these instructions.

The reference is RISC-V little-endian: if a byte model is used, W is assembled from offsets 68,69,70,71 in increasing significance and the store writes those four bytes. A C byte-by-byte model does **not** automatically preserve a single word access's width, atomicity, volatile behavior, alignment or fault behavior.

## Register boundary

Entry values actually read by the explicit pre-call instructions: `sp` and memory described above. No incoming `a3/a4/a5` value is needed. Other registers are unchanged by the pre-call instructions and may be implicit inputs to `0xd4ea`; its complete input contract is unknown, including `a0`–`a2`, `a6`–`a7`, saved registers, `gp`, `tp`, stack and other machine state. Do not infer that the call has no arguments from this fragment.

Immediately before `jal`, on **both** paths: `sp=S`, `a3=0xfffc00ff`, `a4=W & 0xfffc00ff`, `a5=(P<<8)|a4`; other registers retain their entry values. At callee entry `ra=0x146ac`; PC is `0xd4ea`. On B=8, P depends on H,L; on B≠8 it is 1. The call may clobber registers and memory, return arbitrary values, or not return; ABI preservation cannot be assumed without proving the callee/calling convention. In particular `a0` after return is unknown: the reference continuation at `0x146ac` immediately reads it (`andi a0,a0,1023`), and `0x146b0` uses `sp`. A returning path must therefore account for these live continuation inputs, plus any further downstream register/state liveness established by CFG analysis. The link register is overwritten by `jal`, not preserved from entry.

## C interface and portability obligations

A prospective interface should represent the incoming frame and external operation explicitly, with separate sequenced statements for the branch read, conditional high then low reads, word read, word write, and call. It must not eagerly read 44/45 on the other path, cache across the call, reorder accesses, or assume `restrict`/non-aliasing. Function argument evaluation order is unspecified in C; do not put dependent reads, writes, or a call in separate arguments or unsequenced operands. Separate full expressions establish the intended abstract-machine order, but do not by themselves guarantee hardware bus transactions or synchronization.

Require `CHAR_BIT == 8` and exact-width unsigned integer types if using `uint8_t`/`uint32_t`; these types are optional in C. Promote bytes to an unsigned type wide enough **before** shifting, and use unsigned 32-bit masks/operations: ordinary integer promotions and signed shifts need not implement RV32 behavior. The mask is `UINT32_C(0xfffc00ff)`, not a signed negative-shift expression. A pointer derived from the frame must point within a live object whose extent covers every accessed byte through offset 71; numeric adjacency of separate objects is insufficient, and all pointer arithmetic must remain within that object or one-past. Establish validity, lifetime, permissions, provenance, and no address wrap. A typed 32-bit dereference additionally requires alignment and compatible effective type; byte representation plus explicit endian conversion avoids those particular typed-access assumptions but changes access granularity. Do not cast an arbitrary integer stack address to a portable C object pointer and presume validity.

The actual storage and external call may be volatile, device-backed, aliased, asynchronous, or otherwise observable. Qualifiers and implementation-specific MMIO guarantees must be determined independently; `volatile` alone is neither atomicity nor a concurrency/ordering protocol. C data races are undefined, and an unknown external call can access aliases or alter frame contents. A plain C helper cannot promise the original register-level calling convention, `ra`, stack placement, access widths, or call effects merely by expressing the arithmetic.

## Insertion gate — not established

Do not insert this sketch into the dispatcher based solely on the local arithmetic. First establish a **formal guard** over entry PC/reachability, frame object extent and alignment, memory permissions and access semantics, integer widths/endian, aliasing and interference, call target/ABI/side effects/return behavior, and preservation of all live machine state. Build and review the surrounding CFG, including incoming edges into the interval, both branch edges and the call/return edge, continuation liveness and exceptional/nonreturn paths. Prove the guard at every proposed insertion point and verify the mapping of every observed state transition under that guard. None of those integration obligations is discharged here.
