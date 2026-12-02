# 0x14686 branch segment: C integration boundaries

This is a static reading of the earlier bounded decodes and the actual source, not a fresh execution, simulation, compilation, reachability proof, or binary/source equivalence proof. The reference is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, mapped at 0x8000; the earlier surveys pin SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Raw encodings below are instruction values, not file-order byte strings. The earlier tests' expected decode is in `experiments/v4160-opaque-14686-fallthrough-turn27/test_survey.py`; branch-only effects are in `experiments/v4160-opaque-14682-branch-effects-turn28/README.md`.

## Boundary and evidence

The preceding `0x14676 jal ra,0x82a8` has sequential return address 0x1467a. Only if that external call returns to it with an appropriate frame does the following sequence apply. It may have changed memory and caller-saved registers: **no resulting byte, register value, or branch outcome is known**. Even restoration of sp is an assumption, not established here.

| PC | raw | instruction | direct effect |
|---|---|---|---|
| 1467a | — | `lbu a3,38(sp)` | read byte sp+38 |
| 1467e | — | `c.li a4,8` | a4=8 |
| 14680 | — | `c.li a5,1` | a5=1 |
| 14682 | 00e69a63 | `bne a3,a4,0x14696` | unequal: join; equal: fallthrough |
| 14686 | 02d14783 | `lbu a5,45(sp)` | read byte sp+45 |
| 1468a | 02c14703 | `lbu a4,44(sp)` | read byte sp+44 |
| 1468e | 07a2 | `c.slli a5,8` | shift a5 |
| 14690 | 8fd9 | `c.or a5,a4` | combine bytes |
| 14692 | 3ff7f793 | `andi a5,a5,1023` | retain low 10 bits |
| 14696 | 4716 | `c.lwsp a4,68(sp)` | read word sp+68..71 |
| 14698 | fffc06b7 | `lui a3,0xfffc0` | a3=0xfffc0000 |
| 1469c | 0ff68693 | `addi a3,a3,255` | a3=0xfffc00ff |
| 146a0 | 8f75 | `c.and a4,a3` | mask loaded word |
| 146a2 | 07a2 | `c.slli a5,8` | shift selected value |
| 146a4 | 8fd9 | `c.or a5,a4` | combine |
| 146a6 | c2be | `c.swsp a5,68(sp)` | write word sp+68..71 |
| 146a8 | e43f80ef | `jal ra,0xd4ea` | ra=0x146ac, transfer to callee |

The first three instructions are transcribed from the actual `src/native/receive/ota_dispatch_1467a.inc` and independently described in `experiments/v4160-opaque-1467a-successor-turn26/README.md`; their raw encodings are not asserted here. The join and call are also documented in `experiments/v4160-opaque-14696-taken-turn27/README.md`. The differing segment is precisely `[0x14686,0x14696)`; `[0x14696,0x146a8)` is shared. The call is not part of the pure arithmetic segment.

## Conditional interface, before the call

Let S be the value of sp at 0x1467a, B[i] the byte at S+i at the relevant read, and W the little-endian 32-bit word read at S+68. Assuming uninterrupted successful ordinary-memory accesses and no intervening concurrent mutation, on entry at 0x1467a the direct inputs are S, B[38], B[68..71], and, only when B[38]==8, B[44..45]. No incoming a3/a4/a5 value is needed at this entry: they are overwritten before use. Starting instead at 0x14686 presupposes the fallthrough edge and needs S, B[44..45], and B[68..71]; entering the join directly needs S and the incoming a5, which is 1 specifically on the taken edge from this predecessor.

Define `v = B[38] == 8 ? (((B[45] << 8) | B[44]) & 0x3ff) : 1` and `r = (W & 0xfffc00ff) | (v << 8)`. On successful completion at 0x146a8 **before executing jal**, sp is unchanged, a3/x13 is 0xfffc00ff, a4/x14 is `W & 0xfffc00ff`, and a5/x15 is r. The direct write is exactly S+68..71 containing r in little-endian order; no writes occur in the differing segment. The taken edge does not read S+44 or S+45. At execution of jal, ra/x1 becomes 0x146ac; other untouched registers are unchanged by these listed instructions, not necessarily by the prior or subsequent call. This is a symbolic conditional contract, not actual observed output. Faults, interrupts, MMIO and concurrent changes can invalidate this simple summary; a fault can leave only a prefix of effects.

At 0x146ac the earlier successor survey lists `andi a0,a0,1023` and later a read and write at sp+68..71 before another call (`experiments/v4160-opaque-146ac-successor-turn28/README.md`). These are **after** 0xd4ea: its return, a0, frame contents, and effects are unknown here. Do not propagate r or any register through that call without a separate proven contract.

## Requirements for an ISO C model

A portable model needs explicit byte storage with valid object bounds and lifetimes for every actually accessed byte, writable S+68..71, and defined sequencing/aliasing for the reads and write. Use unsigned fixed-width 32-bit arithmetic where available, explicit casts before shifting, and explicit byte assembly/disassembly for little-endian W and r; do not cast an arbitrary byte pointer to `uint32_t *` (alignment, effective type and host endianness). If `uint32_t` or 8-bit bytes are unavailable, state and implement an equivalent representation instead of assuming them. The branch must avoid reading bytes 44/45 on the taken edge, including for fault/MMIO-sensitive models.

RV32 register arithmetic and effective addresses wrap modulo 2^32; ISO C pointer arithmetic outside an object, including wraparound, is not a valid substitute. Either restrict S and offsets to a non-wrapping valid object, or explicitly model 32-bit addresses with checked mapping and equivalent faults. The word load/store requires an environment where S+68 is word aligned and accessible, or a separately established misaligned-access contract: RV32 execution environments can trap or handle misalignment differently. Little-endian word layout is an explicit target/environment assumption, not a property of all C hosts. Ordinary byte operations do not by themselves reproduce volatile/MMIO access width, ordering, atomicity, traps, or asynchronous observers; exclude those or model them separately.

## Placement and integration guard

The actual formal source marker is `src/native/receive/ota_dispatch_1467a.inc`: `tsl9_ota_dispatch_1467a`, `naked, used`, section `.tsl9_ota_dispatch20`, local `.Ldispatch20`, and the explicit `jal ra, tsl9_dispatch20_leaf_d4ea`. It starts at the predecessor, not at 0x14686; there is no separate `ota_dispatch_14686.inc` at the callsite according to `experiments/v4160-d4ea-callsite-source-turn32/index.py`. `scripts/source-ota-epilogue.py:582-600` statically specifies a 50-byte section, branch and call relocations, a diagnostic link at 0x1467a and symbol definition at 0xd4ea. These are checks in source, not a fresh build result or proof of symbol identity at runtime.

This is an interior continuation of an existing frame, not a normal C function entry/return. A standalone C function can express the conditional value transform but cannot simply replace it: it must preserve or explicitly transfer the live register/frame state, both branch paths, exact continuation and call/return behavior, and any required ABI/stack rules. The subsequent call may alter state; the caller's and callee's actual contracts and reachability are not established. The build guard in `experiments/v4160-opaque-payload-build-guard-turn22/README.md` describes a separate conditional payload flow with explicit section/provider/byte checks; it does not establish that replacing this fragment is accepted, nor that the fragment is directly linked as a provider. Any integration needs a justified scoped guard and source/placement change, not just an isolated C candidate.

## Unknowns and minimal testable obligations

* Establish entry reachability, sp/frame ownership and the return and side effects of the preceding 0x82a8 call; do not infer concrete output from it.
* Prove memory validity, alignment, byte order, wrapping policy, ordinary-memory/concurrency assumptions, and behavior on faults for the intended domain.
* Independently check reference bytes, source marker, branch edges, relocation/placement and any incoming edges; the earlier bounded decoders and pins are local evidence, not provenance or a full CFG.
* Compare a byte-based C model against the specified two-path symbolic contract, including B[38] values 8 and non-8, byte/mask extremes, unchanged surrounding bytes, and no read of 44/45 on the taken path. Separately test rejection or explicit handling of out-of-range, wrap and unaligned inputs.
* Establish live-in/live-out registers and a continuation/ABI bridge through 0xd4ea and 0x146ac, including clobbers, memory effects and non-return; validate the actual applicable source/build guard, layout, relocations and negative controls before proposing insertion. Such tests are future obligations, not results of this static note.
