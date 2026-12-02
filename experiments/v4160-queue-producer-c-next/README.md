# v4.1.60 queue producer: bounded host C reconstruction

`producer.c` is a semantic candidate for the producer at `0x12bc8`, not a byte-identical build. It scans 32 twelve-byte slots for the first zero halfword, writes ID low 16 bits and length low 8 bits, calls an opaque provider with destination `slot+3`, source, the **full 32-bit length**, and the full tag as its fourth argument, then writes tag low 8 bits at `slot+11` on normal return. A full queue makes no call or write. Zero or high-only IDs can leave a slot apparently empty. There is deliberately no ID or length validation, clipping, or protective overflow check. The provider, not this candidate, decides what to copy. Its writes may cross slot boundaries or overwrite metadata; `slot+11` is written after it returns.

The C model represents the halfword store as two byte stores for portable little-endian byte layout, not as an atomic hardware halfword transaction. No equivalence is claimed under concurrent observation, interrupts, invalid pointers, overlapping source/provider behavior, faults, non-returning callbacks, ABI violations, or access outside valid C objects. The actual function pointer at `0x4004c` and provider behavior are not established by this experiment. No physical device is involved.

## Test

On this Windows host, run from the repository root:

```
set PYTHONDONTWRITEBYTECODE=1
python experiments/v4160-queue-producer-c-next/test.py
python -O experiments/v4160-queue-producer-c-next/test.py
```

`test.py` copies `build.bat` and `producer.c` into a fresh temporary directory and builds optimized MSVC C11 and C++17 DLLs there using Visual Studio 2022 BuildTools `vcvars64.bat`. The absolute toolchain location in the batch file is host-specific. The setup printed a `vswhere.exe` not found warning on this host but both compilations and links succeeded.

The test pins the original 76800-byte firmware SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` and imports the bounded `analysis/test_v4160_zero_id_queue_cpu.py` interpreter. It stops at the provider boundary, records all four arguments and queue state, applies synthetic writes, and resumes the original instruction stream. A host callback applies the same effects. Cases cover 32 first-free positions and full queue, six IDs, lengths 0, 1, 8, 9, 255 and 256, two tags and two provider effects, with mixed occupied and empty later slots. The synthetic provider does not perform an actual length-sized copy; passing lengths tests argument forwarding, not provider copy semantics or overflow. Return-register behavior, atomicity, interrupts, faults and actual hardware are not validated.

Observed here: normal Python and `python -O` each passed 4,752 differential cases in C11 and 4,752 in C++17 (19,008 comparisons total). Explicit runtime checks remain active under `-O`.
