# Compiled dispatch handoff

Run on Windows with the existing Visual Studio Build Tools `vcvars64.bat` at the path in `verify.py`, and the pinned decoded BIN and both sibling semantic experiments present:

```cmd
set PYTHONDONTWRITEBYTECODE=1
python experiments/v4160-dispatch-c-handoff-next/verify.py
python -O experiments/v4160-dispatch-c-handoff-next/verify.py
```

The harness loads the existing two independent bounded BIN decoders and checks their full-image SHA-256 and exact instruction windows. It compiles each existing `model.c` directly into its own DLL in C11 and C++17. Both functions receive the same 32-element `uint32_t` register array; the second runs only when the first returns `0x14b9c`. The comparison covers all registers, final PC and synthetic read events against the composed decoders. It enumerates 256 byte values, four s2 values and three read addresses (3,072 cases per build), including explicit byte 2 and 3 destinations and register checks. The callback returns successfully and does not mutate registers. A separately compiled second-model branch inversion must produce mismatches. DLLs are explicitly unloaded before the temporary build directory is removed, including on failure.

## Limitations

This is an offline bounded comparison, not a device test or a proof of the surrounding firmware. The decoder and C models come from the sibling experiments and share their assumptions. Only the enumerated register patterns and addresses are tested; the read event is synthetic and the callback always succeeds without other modeled-state effects. Faults, reentrancy, concurrency, memory beyond this read, and execution outside the two windows are not modeled. The harness requires the pinned image and the configured Windows MSVC toolchain; it does not download either.
