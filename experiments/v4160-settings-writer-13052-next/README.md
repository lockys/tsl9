# V4.1.60 writer 0x13052: offline callback projection

`projection.c` is a readable host-side projection, not target firmware. The original function already has C/assembly in `src/native/startup/settings_defaults.c`; this experiment **does not add original-function coverage** or establish target binary equivalence.

## Evidence and semantics

`test.py` pins `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` at 76,800 bytes and SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The file offset is address minus `0x8000`. An address-bound finite interpreter accepts only the exact 16 encodings at `0x13052..0x13083`, rejects unknown encodings, and evaluates their effects independently of the C projection. The `auipc` at `0x13064` and following addi yield **0x2000c694**; the supplied report's 0x2000a694 is incorrect.

The entry reads the word at `0x4004c`, reserves 272 bytes, stores RA at live SP+268, sets a0=SP, a1=0x2000c694 and a2=256, and calls the loaded target with bit 0 cleared. After synthetic return it calls 0x9c0a with a0=0x08077600 and a1=current SP; a2 may have been changed by the first callee. After the second synthetic return, it loads RA from current SP+268, adds 272 to current SP, and returns to RA with bit 0 cleared. The hooks are **synthetic external callees**, not claims about actual provider identity, behavior, successful data copy, flash operation, or normal return.

Callbacks may change x1..x31 and modeled RAM but must preserve x0=0. Entry and every memory/call callback boundary are checked: violation returns status 4 immediately, even if the callback also failed; state and prior side effects are not rolled back or repaired, and x0 can remain nonzero. A callback that corrupts and restores x0 before returning cannot be detected. A nonzero call result asserts that the specified continuation was reached, regardless of changes to PC or RA; it does not model arbitrary real callee return control flow. Zero gives status 3. Invalid load/store give status 1/2 unless x0 validation fails first.

The tests change registers and RAM, including a combined new-SP frame and partial source/buffer bytes. Events record wrapper memory callback attempts (including failures) and call snapshots, plus explicitly added synthetic provider-write events; they are not a complete provider read/write trace. The memory callbacks specify access validity; this test model rejects missing bytes and unaligned word accesses, a test policy rather than a claim about hardware faults.

## Reproduction and results

From the repository root on this Windows host (MSVC Build Tools `vcvars64.bat` path is in `test.py`):

```text
python -B experiments/v4160-settings-writer-13052-next/test.py
python -B -O experiments/v4160-settings-writer-13052-next/test.py
```

Each command compiles and executes the projection as C11 and C++17 in a temporary directory and checks 360 cases per language: 20 seeds across normal, alias, live-SP, combined provider, failure, no-return, and x0-violation scenarios. The comparison covers status, registers, modeled PC, mapped RAM, wrapper access events and call snapshots, plus explicitly recorded provider writes. Independent concrete expectations check both live-SP cases and the combined case, including the new-frame restore. Each language rejects three temporary projection mutations (wrong a1, wrong RA restore offset, wrong second-call SP); each run also rejects truncated/modified image pins and a one-bit mutation at each of the 50 instruction bytes. No test uses Python or C `assert` for decisions, including under `python -O`.

## Limitations

This is bounded testing, not a general RISC-V emulator, formal proof, device test, or independently observed execution of the unknown callees. The decoder uses an explicit address/byte table and manually specified instruction semantics; it is therefore susceptible to shared interpretation mistakes despite concrete seam checks. Memory is a small synthetic byte map, word accesses are modeled atomically, and instruction-level fault PC, traps, interrupts, real flash, and asynchronous effects are not modeled. PC tracks selected boundaries only, never a fault PC: on slot-load or save failure it retains entry PC; on restore failure it is 0x1307c; on no-return it is whatever the callback leaves; on x0 violation it is the value at the detected boundary. DONE uses restored RA with bit 0 cleared. None identifies a faulting instruction. Tests require synthetic continuation assertions where specified and do not establish actual runtime behavior. Build artifacts are directed to an OS temporary directory; Windows may retain a loaded DLL or temporary directory until process exit. No existing source or BIN is modified, no device is contacted, and no git command is used.
