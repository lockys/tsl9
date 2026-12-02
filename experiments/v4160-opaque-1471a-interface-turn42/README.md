# 0x1471a conditional interface — static inspection

## Scope and inputs

This note inspects the formal reconstruction [`ota_dispatch_1471a.inc`](../../src/native/receive/ota_dispatch_1471a.inc), from 0x1471a through the JAL at 0x14738, against the earlier [bounded successor ledger](../v4160-opaque-1471a-successor-turn41/README.md) and its `ledger.py` literal records. The ledger records reference BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, image base 0x8000, and source SHA-256 `3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1`; these are prior pins, not newly computed verification. The source is a reconstruction, not proof of vendor source or a standalone function boundary.

The preceding 0x14716 call has link 0x1471a. The [0x1008a static ledger](../v4160-1008a-callee-turn41/README.md) describes a conditional load from 0x2000bfa8 and return via ra; its loaded value is unknown. This interface is conditional on control reaching 0x1471a, successful preceding execution, and the relevant state at that instant. It does not establish reachability, a runtime return, or preservation across the call. In particular, the exact **input target sp value is unknown**: call it `S`, the 32-bit architectural value at 0x1471a, not the host stack pointer or an assumed constant. Interpreting it as the dispatcher's frame base additionally requires restoration of the caller's sp.

The entry fragment [`ota_entry_14056.inc`](../../src/native/receive/ota_entry_14056.inc) subtracts 192 from its incoming sp. Conditional on this being the same activation and sp being restored, its frame is `[S, S+192)` (offsets 0..191), with entry sp = S+192; neither absolute address nor that relationship is established by this window. RV32 address additions wrap modulo 2^32; the interval notation assumes no wrap when used as a C object. The pointer passed at S+48 and length register 29 nominally identify offsets 48..76 inclusive, entirely inside that conditional frame. Validity, initialization and interpretation of those 29 bytes are not established.

## Ordered effects

`X` is a0 at 0x1471a, `Q` is s1 there, and `W` is the 32-bit word loaded at `(S+72) mod 2^32`. All are unknown inputs. Source spelling and ledger encoding can differ without changing this transcription: `addi a2, sp, 48` is recorded as `c.addi4spn`, and `li a1, 208` as `addi`.

| PC | instruction | effect, conditional on successful accesses |
|---|---|---|
| 1471a | `c.lwsp a5, 72(sp)` | load W into a5 |
| 1471c | `slli a4, a0, 14` | a4 = low 32 bits of X << 14 |
| 14720 | `c.srli a0, 18` | a0 = X >> 18, logical |
| 14722 | `c.slli a5, 18` | a5 = low 32 bits of W << 18 |
| 14724 | `c.srli a5, 18` | a5 = W & 0x3fff |
| 14726 | `c.or a5, a4` | a5 = Y = (W & 0x3fff) OR ((X << 14) mod 2^32) |
| 14728 | `c.swsp a5, 72(sp)` | store Y as a 32-bit word at S+72 |
| 1472a | `sb a0, 76(sp)` | store low byte of X >> 18 at S+76 |
| 1472e | `c.li a3, 29` | a3 = 29 |
| 14730 | `c.addi4spn a2, sp, 48` | a2 = (S+48) mod 2^32 |
| 14732 | `addi a1, zero, 208` | a1 = 208 (0xd0) |
| 14736 | `c.mv a0, s1` | a0 = Q |
| 14738 | `jal ra, 0x8a56` | ra = 0x1473c; transfer to 0x8a56 |

Assuming little-endian, eight-bit bytes, offsets 72..75 after the word store contain Y bits 7:0, 15:8, 23:16, 31:24 respectively; offset 76 becomes `(X >> 18) & 0xff`. Equivalently Y bits 13:0 preserve W bits 13:0 and Y bits 31:14 receive X bits 17:0; the byte takes X bits 25:18. X bits 31:26 are discarded by these stores. Offsets 72..75 and 76 are distinct on the RV32 modular address space. Only these five bytes are written in this window; offsets 48..71 are not initialized or read here.

Immediately at the JAL transfer: a0 = Q, a1 = 208, a2 = S+48 modulo 2^32, a3 = 29, a4 = `(X << 14) mod 2^32`, a5 = Y, ra = 0x1473c; sp and s1 are unchanged by this window. Prior a1/a2/a3/a4/a5/ra values are overwritten before use; other registers are not modified by these instructions. These are register-level call inputs, not a proved function prototype. The JAL target 0x8a56 is from the bounded BIN ledger; the source uses the named relocation `tsl9_dispatch23_filter_8a56`, whose final binding is not proved by source text alone. Effects, return value, memory access, clobbers, and return from 0x8a56 are **unproven**. The source's subsequent jump is outside this first-transfer boundary and is not evidence that it executes.

## Conditions for a possible C model

This is an architectural dataflow description, not C code or a compiler-equivalence proof. A C model must explicitly implement modulo-2^32 arithmetic, including shifts: use an unsigned type wide enough for the intermediate, e.g. `(uint32_t)((uint64_t)X << 14)`, and unsigned masks and right shifts. Merely declaring `uint32_t` does not universally prevent integer promotions to a wider signed `int`; avoid relying on promoted signed left-shift overflow, implementation-defined signed shifts, or implicit narrowing. `uint32_t` and `uint64_t` must exist. Model address addition as 32-bit numeric arithmetic separately from C pointer arithmetic; C pointers do not wrap as RV32 addresses do.

For an ordinary C-memory comparison, require `CHAR_BIT == 8`, a live writable object covering at least offsets 48..76, valid pointer provenance and in-bounds pointer arithmetic, no address-space wrap, and successful accesses. A byte-array representation may assemble/disassemble little-endian words using unsigned character accesses, with casts to a sufficiently wide unsigned type **before** shifting; alternatively a `uint32_t` lvalue requires proper alignment, effective type, object lifetime and target byte order. Do not cast an arbitrary byte buffer to `uint32_t *` and assume aliasing or alignment are valid. The target word access at S+72 must be suitably aligned or otherwise supported by the particular architecture/execution environment; no fault-free misaligned behavior is established. Little-endian data layout is an assumption, not a consequence of the instruction bytes.

The equations summarize ordinary non-volatile, non-MMIO memory, with no concurrent agents, interrupts, signals, data races or intermediate observers changing or observing the sequence, and no faults. Aliases to the frame may exist and observe the writes later; do not assume disjointness from external pointers or from the unknown earlier load address. If modeling several C parameters or objects, preserve their possible alias relationships and store ordering, or state and justify stricter non-alias preconditions. These conditions do not establish actual memory ownership, executable mapping, ABI conformance, timing, atomicity, or compiler-generated machine-code equivalence.

## Verification boundary

Static cross-check of the formal source against the previously recorded literal instruction ledger and preceding 0x1008a/0x14700 notes; no new binary decode, compiler, unindexed tool, target simulation, hardware run, or modification to source/old experiments. No actual runtime state or end-to-end behavior is proved.
