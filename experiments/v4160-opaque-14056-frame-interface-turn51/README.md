# 0x14056 candidate frame interface — static, conditional

## Pinned inputs and scope

These are the actual files read, with byte lengths and SHA-256 (entire files):

| Input | Length | SHA-256 |
|---|---:|---|
| [`src/native/receive/ota_entry_14056.inc`](../../src/native/receive/ota_entry_14056.inc) | 1048 | `33be2af04d9e54520c8b748c9a5d3efe66b1948fb7c3aa5483a933c605348e10` |
| [`src/native/receive/ota_epilogue_14098.inc`](../../src/native/receive/ota_epilogue_14098.inc) | 522 | `040e230d43f963706f6717399a6f62e2678a93ac8c6f3315f338c1c7ad38fe5f` |
| [`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`](../../firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin) | 76800 | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` |

Reference is mapped at `0x8000`, so file offset = PC − `0x8000`. The candidate **prologue alone** covers `[0x14056,0x14062)` (12 bytes, file offsets `[0xc056,0xc062)`); it is not the entire 66-byte entry fragment `[0x14056,0x14098)`. Reference epilogue covers `[0x14098,0x140a6)` (14 bytes, offsets `[0xc098,0xc0a6)`). No bytes between these windows are claimed as part of the prologue.

| PC | Reference bytes | Source instruction / static RV32C interpretation |
|---|---|---|
| 14056 | 31 71 | `addi sp, sp, -192` / c.addi16sp |
| 14058 | 22 dd | `sw s0, 184(sp)` / c.swsp |
| 1405a | 26 db | `sw s1, 180(sp)` / c.swsp |
| 1405c | 4a d9 | `sw s2, 176(sp)` / c.swsp |
| 1405e | 06 df | `sw ra, 188(sp)` / c.swsp |
| 14060 | 4e d7 | `sw s3, 172(sp)` / c.swsp |
| 14098 | fa 50 | `lw ra, 188(sp)` / c.lwsp |
| 1409a | 6a 54 | `lw s0, 184(sp)` / c.lwsp |
| 1409c | da 54 | `lw s1, 180(sp)` / c.lwsp |
| 1409e | 4a 59 | `lw s2, 176(sp)` / c.lwsp |
| 140a0 | ba 59 | `lw s3, 172(sp)` / c.lwsp |
| 140a2 | 29 61 | `addi sp, sp, 192` / c.addi16sp |
| 140a4 | 82 80 | `ret` / c.jr ra |

Interpretation follows the bounded static witness in [turn 50](../v4160-14098-frame-provenance-turn50/README.md); this turn independently read the raw bytes and hashes, not an instruction decoder or compiled object. Source instructions are assembler text, not proof that a fresh build emits those bytes.

## Frame mapping and paired restore

Let `S` be SP immediately before the candidate allocation and `F = S - 192` be SP immediately after it, assuming RV32 arithmetic does not wrap and the frame is valid. The allocation is `[F,S)`. Each slot is four bytes, with the following exact start offsets and half-open ranges:

| Saved entry value | Relative to F | Relative to S | Store PC → load PC |
|---|---|---|---|
| s3 | `[172,176)` | `[-20,-16)` | 14060 → 140a0 |
| s2 | `[176,180)` | `[-16,-12)` | 1405c → 1409e |
| s1 | `[180,184)` | `[-12,-8)` | 1405a → 1409c |
| s0 | `[184,188)` | `[-8,-4)` | 14058 → 1409a |
| ra | `[188,192)` | `[-4,0)` | 1405e → 14098 |

The actual epilogue source loads the same five registers at these offsets, then adds 192 to SP and returns via restored `ra`. If it starts with SP = F and each saved word remains intact, those loads recover the entry values and SP becomes S; order of restores differs from the stores. This correspondence does not establish that execution reaches this epilogue from this prologue.

## Candidate isolated C interface, not a proven ABI

A hypothetical C model could accept an explicit snapshot `{sp, ra, s0, s1, s2, s3}` plus a writable byte-addressed memory abstraction, return adjusted SP, and write those five 32-bit values at the above offsets. It must define RV32 word representation (little-endian), 32-bit arithmetic, non-wrapping valid writable/aligned addresses and input register values; an epilogue model additionally needs readable unchanged slots. It models only the allocation and five stores, not the subsequent moves, branches, call, other stack contents or a normal C function's compiler-owned stack. Such a model is a proposal, not existing source, a reconstructed original C signature, an independent callable ABI, or evidence of compiler output.

The paired conclusion additionally requires the prologue to execute completely from the assumed entry, a control-flow path reaching the specified epilogue, the same frame instance and SP = F at its loads, valid permitted memory and correct instruction execution, and no intervening changes to any saved bytes. In particular, callee behavior and return, caller/callee register clobbers, stack adjustments, pointer aliases, interrupts, DMA, other agents and nested or overlapping frames are **not proven** harmless. The source has a later call to `0x9c4a`; matching offsets do not prove its callee preserves these slots or SP. ABI conventions alone cannot exclude writes via aliases. Nor is a genuine function boundary, reachability, runtime behavior or hardware compatibility established.

## Method

Only the indexed Python `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe` was run, for raw file reads, hex slices and SHA-256; no ISA emulation, compiler, target or hardware execution. No existing source or prior experiment was modified. This is a bounded static interface hypothesis, not a frame-preservation proof.
