# Bounded queue-return experiment

Offline only. The default input is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, read without modification and checked against SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. File offsets correspond to addresses minus `0x8000`. Five selected instructions are fetched from the input and decoded, including sign-extended branch/jump immediates and operands. The alternate digest parameter exists solely for in-memory mutant tests; it is not original-image authentication.

Original decoded edges: JAL at `0x12d72` targets `0x12a08` and gives link `0x12d76`; compressed jump at `0x12d76` targets `0x12cee`. At `0x12cee`, `s1` is incremented modulo 2^32; `0x12cf0` loads `a5=32`; `0x12cf4` branches to `0x12c86` if unequal, otherwise falls through to `0x12cf8`. The model stops at that next PC. For initial `s1` 30, 31, and `0xffffffff`, respectively, results are `(31, 0x12c86)`, `(32, 0x12cf8)`, and `(0, 0x12c86)`.

`run` starts after a **synthetic assumption** that the external callee has returned with `ra=0x12d76` and preserved `s1`. It does not execute the callee, validate its behavior, or establish that this assumption holds. This is a bounded selected-instruction semantic model, not an independent CPU or a complete emulator. It makes no hardware, ABI, transmission, or real-world execution claims. The call target is decoded for evidence, not executed. If the jump mutant leaves the selected continuation, execution fails closed; decoder output can still expose the changed target.

From repository root, run without writing bytecode:

```
python -B experiments/v4160-queue-return-12d76-next/test_decoder.py
python -B -O experiments/v4160-queue-return-12d76-next/test_decoder.py
python -B experiments/v4160-queue-return-12d76-next/decoder.py
```

Tests include wrong hash, short input, wrong opcodes/operands, rehashed immediate mutations, explicit synthetic return guard and wraparound. Six exact mutated jump/branch targets (including sign-bit toggles) were independently derived and checked using offline `rasm2`; this does not establish runtime reachability or independent CPU execution.
