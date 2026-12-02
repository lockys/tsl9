# 90cc match projection — bounded synthetic host model

`match_projection.c` is a standalone C11/C++ host projection, **not** firmware source or target execution. It begins at the synthetic 0x90cc register/RAM boundary and stops before 0x910e. Registers are 32-bit unsigned. The memory callback handles each attempted access atomically and must record its access event even on fault; `step` records instruction PCs. The provider callback receives the indirect target with bit 0 cleared and the live registers, can use the same context to change RAM, and explicitly reports return/non-return and next PC. A return to anything other than 0x90e0 stops; no ABI preservation is assumed. The tail recomputes the slot using provider-modified s0 and s1, before restoring s0 from the provider-modified stack. The callback must not corrupt x0; the projection restores it to zero after the callback. Callbacks are trusted host code. Memory-fault status relies on the callback honoring the atomic-access contract.

## Reproduction and coverage

From this directory:

```
python -B -m unittest -v test_match_projection
python -B -O -m unittest -v test_match_projection
```

The test invokes the repository's existing `vcvars64.bat`/MSVC host build pattern on Windows, and `cc`/`c++` on other hosts. It builds and loads temporary shared libraries with ctypes, compiling the C source as C11 and C++17 at `/Od` and `/O2` (or `-O0`/`-O2`); it does not execute firmware or connect a device. Builds use the installed host toolchain and its environment; these tests do not establish toolchain authenticity or dependency closure.

The C result is compared with the fixed-SHA BIN-backed finite prefix/call/tail Python decoders: status and PC, all 32 registers, entire synthetic RAM, access-event order including failing attempts, and executed-PC trace. Before the provider overwrites state, its target, all 32 incoming registers and RAM are separately compared to the call decoder. Coverage includes all 15 slot indices, zero and nonzero payloads, explicit provider return, non-return and wrong return, and modified s0/s1/gp/sp/ra/RAM. The zero-payload alias fixture places the stack on the original slot; the nonzero alias fixture has the provider place the stack on the recomputed slot. Non-alias and alias fixtures cover bytewise denied and absent memory; address-wide fault injection skips a later access when an earlier alias necessarily faults first, rather than claiming coverage of that later PC. A byte restored by the provider is removed after its callback in the missing-byte case. For targeted faults, PC, last attempted event and committed RAM are checked.

Separately written existing prefix/call and tail expectations check the decoder for the 15-slot normal-return fixtures. Actually compiled C source mutants cover tail stride, byte-load width, swapped store destinations, link register and a0 at provider entry. The store swap is tested both successfully and with a synthetic fault at the second store, checking each committed first write. Normal and optimized Python runs both execute the same matrix.

**Event scope:** access events contain only type, PC, address and width, without values. Instruction steps, access events and provider snapshots are separate streams; no unified cross-callback chronological/value trace is asserted. RAM snapshots and register results are compared separately.

The decoders check the 76800-byte BIN against SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` and check their instruction slices. They share instruction identity and semantics infrastructure with the surrounding Python work; the handwritten expectations are not an independent ISA emulator. These tests are bounded synthetic evidence, not exhaustive proof, hardware observation, real provider behavior, or binary-equivalent source reconstruction. The stop-before-0x910e boundary does not execute that jump.
