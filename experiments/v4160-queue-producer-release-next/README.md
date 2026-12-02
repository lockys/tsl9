# v4.1.60 queue producer: offline differential verification

This directory is self-contained except for Python 3, a host C/C++ compiler and the caller-supplied original decoded BIN. No firmware or compiled binaries are distributed here. It checks the 76,800-byte BIN against SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` before execution; the input is only read, never modified. The interpreter runs bounded RV32 instruction slices, not the firmware on a device.

Change into this directory first, then run with paths appropriate to your system:

```
python test.py /path/to/original.bin --family gcc --compiler gcc
python -O test.py /path/to/original.bin --family gcc --compiler gcc
```

Alternatively set `CC` to the compiler **executable** and omit `--compiler`; the option takes precedence. It is not a shell command and cannot contain flags. GCC-compatible compilers must support C11, C++17 and shared-library linking; choose an executable able to compile both languages (and install the C++ toolchain if needed). On Windows, MSVC is also supported using `--family msvc --compiler cl` from a Developer Command Prompt with the compiler, linker, headers and libraries already configured. No Visual Studio environment is discovered or initialized by this script. Compiler errors are failures, not skipped tests. Python and compiler must target compatible host architectures. Compilation and mutations are performed in an OS temporary directory, not this directory; avoid configuring your OS temporary directory inside the repository.

The script first runs the original interpreter's zero-ID, guard, reuse, full-queue and in-memory branch-mutation checks. It then compares C11 and C++17 candidates to the firmware at the provider boundary over 4,752 cases each, including all first-free positions and full queue, six IDs, six lengths, two tags and two synthetic provider effects. Both callback arguments and queue snapshots are compared. Separate source mutations flip bit 16 of the callback's fourth tag or length; the check requires precisely that argument difference while other observed callback fields remain equal. Explicit checks work under `python -O`.

## Provenance and distribution

The candidate was developed in this project from the original instruction sequence and matches `experiments/v4160-queue-producer-c-next/producer.c` (SHA-256 `449973224722e5b4d470e8dc768c165f94178aca267bc14f722521ed745508d1`, published in main commit `4d1b6ba3c663f548dd4a00a421dd45f48cdeafc9`). `oracle.py` adapts the project's local `analysis/test_v4160_zero_id_queue_cpu.py` (SHA-256 `a959f7c953ef902cf6d35ecbe502124713a120c2d70547f707a0e3d2ae62c0a1`); it is not an independent interpreter. No separate license or redistribution permission has been established for the local interpreter; this package remains unpublished pending review. Firmware is not included.

## Limitations

The provider is synthetic: it returns normally, preserves registers, and does not implement a length-sized copy. Tests do not establish actual provider behavior, hardware execution, concurrency, atomicity, invalid pointers, faults, or non-returning callbacks. `producer.c` models little-endian ID storage with two byte writes and is a semantic reconstruction, not a byte-identical build. The provider may write across slots; the candidate writes the tag byte after its return.
