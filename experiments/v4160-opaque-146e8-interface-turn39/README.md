# v4160 `0x146e8` opaque continuation interface (turn 39)

## Scope and evidence

Static reading only: actual [`src/native/receive/ota_dispatch_146e8.inc`](../../src/native/receive/ota_dispatch_146e8.inc), its immediate predecessor [`ota_dispatch_146ac.inc`](../../src/native/receive/ota_dispatch_146ac.inc), and successor [`ota_dispatch_1471a.inc`](../../src/native/receive/ota_dispatch_1471a.inc). The earlier [`tsl9-ota-dispatch22-source` decode](../tsl9-ota-dispatch22-source/README.md) identifies the 50-byte `0x146e8..0x1471a` fragment, its two stack words and calls; its historical byte-match/build claim is not revalidated here. This is a continuation of an existing dispatcher frame, not an independently callable C function or a proved semantic type.

## Entry and ordered effects

Let `S` be the incoming 32-bit stack pointer and `A` the incoming 32-bit `a0`. **`A` is the unknown return from the prior `0xd322` call**, not the return from `0xd4e0`. The predecessor ends in `jal ra, tsl9_dispatch21_leaf_d322`; its return value and possible side effects are not established here. The overall caller/frame state is also unknown: earlier stores do not establish current word values across that opaque call. The trace below is conditional on that call having returned and control reaching `0x146e8` with the required frame intact.

In exact source order (all arithmetic/register values are 32-bit):

1. `a0 &= 3`; `a5 = a0 << 28`.
2. Load the word at `S+68` into `a0`; set `a4 = 0xd0000000 - 1 = 0xcfffffff`; `a0 &= a4`; `a0 |= a5`; store `a0` to `S+68`. Thus this read-modify-write replaces bits 29:28 with `A & 3` and preserves the other bits as read.
3. `jal ra, tsl9_dispatch22_leaf_d4e0`: **this is the first upcoming call**, after the first store. It receives the just-stored word in `a0`; `a4` and `a5` have the values above. `ra` is overwritten with the continuation. Its return, register clobbers, memory effects, and even return to the continuation are not established by this fragment.
4. Conditional on that return, let `B` be its returned `a0`: `a0 &= 127`; `a5 = a0 << 7`.
5. Load the then-current word at `S+72` into `a0`; set `a4 = 0xffffc000 + 127 = 0xffffc07f`; `a0 &= a4`; `a0 |= a5`; store `a0` to `S+72`. This replaces bits 13:7 with `B & 127`, preserving the remaining bits as read **after** the call.
6. `jal ra, tsl9_dispatch22_get_1008a`: second upcoming call, receiving the just-stored second word in `a0`, with `a4 = 0xffffc07f` and `a5 = (B & 127) << 7`; it overwrites `ra`. Its return and effects are unknown. If it returns normally to `0x1471a`, the successor consumes its `a0`; this document does not infer that value or the successor's complete behavior.

The equations describe each local read-modify-write, not a final memory snapshot: either opaque call may alter relevant memory, including the first word, subject only to separately established contracts. No incoming `a4` or `a5` value is needed by these instructions before overwrite; the wider live-register/caller requirements remain unknown.

## Preconditions for a faithful interface

- Entry must be the continuation after `0xd322` returns, with its actual `a0`, live caller state, and the original stack/frame relationship. Supply `A` as an unconstrained input unless an independent contract proves more. Do not conflate it with `B`, the independent unknown return from the later `0xd4e0` call.
- At each corresponding access, `S+68..71` and `S+72..75` must be valid, readable and writable four-byte word locations with the target's required alignment and memory behavior; their initial values are inputs at the time of each load, not assumed constants. `S` must still identify the appropriate frame after the first call; whether the callee preserves it and other needed live state requires a separate calling-contract assumption or evidence. No conclusion about other stack/frame fields follows.
- Both calls must be available with the actual calling convention, control-flow continuation and side effects; model a call that does not return as terminating this trace. The second update requires the first call to return with a meaningful `a0` and the frame still accessible. Reaching the successor likewise requires the second call to return. ABI preservation, interrupt/concurrency and memory ordering assumptions are not established here.
- Preserve the observable order: first load/store, first call, second load/store, second call. If calls, external observers, volatile/device memory, concurrent access or aliases can observe/change the words, an interface must represent those effects; it cannot cache the second word before `0xd4e0` or promise the first word remains unchanged afterward. A plain sequential value model additionally requires no unmodelled interference.

## Machine-to-C boundaries

A portable model should use explicit 32-bit unsigned values and masks: `(w68 & UINT32_C(0xcfffffff)) | ((A & UINT32_C(3)) << 28)` and `(w72 & UINT32_C(0xffffc07f)) | ((B & UINT32_C(127)) << 7)`, evaluated at the respective loads. Ensure the **promoted left operand is unsigned and at least 32 bits**, not merely a `uint8_t`/`uint16_t` promoted to signed `int`; casting to a suitable unsigned type before the shift avoids signed overflow/undefined behavior. On unusual implementations even `uint32_t` can promote to a wider signed `int`; use an unsigned type of sufficient rank/width and explicitly truncate to 32 bits where necessary. These bounded shifts are defined when their unsigned operand has at least 32 value bits; do not rely on signed shifts or signed overflow.

Raw machine addresses are not automatically valid C pointers or C objects. A C representation needs valid object lifetime, bounds, alignment, effective type and provenance; do not cast arbitrary byte storage to `uint32_t *` and assume dereferencing is legal. A byte-based model with explicit target byte order, or `memcpy` into/from a properly typed word for ordinary memory, avoids unaligned/type-punning accesses; neither automatically reproduces volatile, MMIO, atomicity or concurrency semantics. Establish target byte order separately if mapping actual bytes. Keep one coherent backing store for overlapping aliases, including anything accessible to callbacks; do not add `restrict` or assume two separately passed pointers cannot alias other caller/callee state. C data races are undefined, so concurrent observations require an explicit synchronization/atomic model rather than ordinary C loads and stores.

## Verification and limits

Compared the ordered operations and immediates directly against the three cited source fragments and the prior decode description. No target execution, ISA simulation, compiler, hardware, or unindexed external tool was used; no source or earlier experiment files were edited. This note establishes a conditional static interface only, not callee behavior, complete dispatcher correctness, or hardware equivalence.
