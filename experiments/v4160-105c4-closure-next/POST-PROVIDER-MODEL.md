# Synthetic post-provider projection

This is an offline, bounded C11/C++17 transcription, **not a device run**, a provider implementation, or evidence of the real provider's effects. `post_provider_probe.py` decodes the fixed, identity-checked BIN independently; the test compares its result to native host binaries. No source or BIN is changed.

## Interface and scope

`post_provider_model(call, r, ctx, access, pc, target)` starts with the supplied **live** 32-register RV32 state immediately after the call at `0x91b4` or `0x922e`. The caller supplies any synthetic provider effects beforehand. `r[0]` must be zero. It stops *before* executing the next jalr; `pc` is that instruction and `target` is its JALR target with bit zero cleared. Thus it neither invokes the next provider nor writes jalr's link register. Registers and address arithmetic are unsigned modulo 2^32.

After `0x91b4`, s1 (x9), s2 (x18), s0 (x8), s4 (x20), gp (x3), and s3 (x19) are live. The gp byte is read before the slot byte and word writes; this order matters for aliasing. The branch tests **all 32 bits** of s0, so 256 writes a zero byte but takes the nonzero path. That path restores s0, ra, s1, s2, s3, s4 from the current sp in instruction order, reads the tail target and stops at `0x91fc`. The zero path reads the other target and stops at `0x922e`, before its call. After `0x922e`, a0 becomes `(a0 == 0)` and ra, s0, s1, s2, s3, s4 are freshly restored from the supplied live sp frame before stopping at `0x9242`; injected ra is not privileged over frame contents.

The callback receives instruction PC, read/write, RV32 address, width (1 or 4), and value pointer. It must implement a whole little-endian access atomically, provide the read value, and record successful accesses in order. A nonzero callback result stops with -1; already completed register and RAM effects are not rolled back. The model checks word alignment before calling it. Shared memory and aliasing are callback responsibilities; no host pointer is derived from a guest address.

## Verification

From this directory run:

```text
python -m unittest test_post_provider_model -q
python -O -m unittest test_post_provider_model -q
```

On Windows the test invokes MSVC via the existing Build Tools `vcvars64.bat`, building C11 and C++17 at `/Od` and `/O2` in a temporary directory. Elsewhere it uses the host C/C++ compiler at `-O0`/`-O2`. The identical comparator checks all 32 registers, RAM, ordered memory events, stop PC and target against the fixed BIN Python decoder. Cases cover s0=0/1/256/full-width, a0 zero/nonzero, slot/gp/stack alias, odd targets, wrapping addresses, synthetic sp and unmapped/unaligned failure. A compiled mutant truncates the s0 branch to eight bits; the *same* comparator rejects it for s0=256 because stop/target differs. All four configurations run the mutant.

The arithmetic boundary matrix crosses s1 = 15, 16, 31, 32, 33, and UINT32_MAX with s3 = 0, 4294967, 4294968, and UINT32_MAX, on both s0=0 and s0=256 paths: 48 cases, each compared in all four native builds. s2 is chosen modulo 2^32 so `(s2 + 12*s1) mod 2^32` points to mapped slot `0x20003018`; the test verifies both ordered slot writes. Independent expected shift results after low-16 truncation are respectively 32768, 0, 0, 1, 2, 0, including RV32's five-bit shift-count mask. For the four s3 values, the wrapped products by 1000 are 0, 4294967000, 704, 4294966296 and the unsigned quotients by 625 are 0, 6871947, 1, 6871946. The test checks decoder intermediate results and compares final host registers, RAM, events and stops to the decoder.

## Explicit limits

Only the two call boundaries and their listed paths are modeled. Invalid call, null interface pointers, nonzero x0, callback failure, and misaligned word accesses return -1. No provider body, call execution, arbitrary control flow, concurrency, device timing, peripherals, traps, misaligned-access emulation, or hardware behavior is modeled. RAM mapping, permissions, event capacity and atomicity are determined by the callback, not the C model. The test callback supports mapped synthetic RAM only and rejects ROM accesses; unlike the Python decoder it does not supply ROM bytes as data. The decoder independently rejects incorrect BIN identity and malformed memory; the C function itself accepts no BIN and cannot check its identity. Failure tests assert rejection, not equivalence of partial state on errors. Compiler/ABI output is host execution, not RV32 code-generation equivalence.
