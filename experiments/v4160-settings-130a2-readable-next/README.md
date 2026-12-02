# 0x130a2 readable continuation experiment

`candidate.c` models only `[0x130a2, 0x130d6)`, after the indirect provider has already returned. The caller supplies active `s0`, `sp`, `ra` and RAM; no assumptions are made about provider behavior. Reads and writes are recorded in instruction order, including stack restores after data writes, so stack/data aliasing is observable. The tail target is represented as `pc = 0x13052`; the writer is not executed. This is a dataflow candidate, not a byte-identical firmware replacement. It does not model all machine registers, including `a4` and `a5`, and cannot establish the complete state at the tail target.

`test.py` verifies the whole original BIN SHA-256, then decodes bytes at PC minus `0x8000`. The decoder is deliberately finite: it recognizes only the 17 exact encodings appearing in this continuation, not general RV32 or arbitrary valid variants. Unknown instructions are rejected, and the tail encoding is accepted only at its original PC. Its operation semantics are independently spelled out but still require human review; differential agreement is not a proof of hardware behavior.

The access log is reset at entry (count and all eight slots); callers need not initialize it. Each valid access occupies one slot, and a full log sets `fault` without accessing RAM or appending. This continuation normally uses seven slots. `fault` is otherwise preserved; out-of-range accesses also set it, and execution continues, so faulting executions are not a hardware fault model. Address arithmetic uses uint32 wraparound.

RAM is a 1024-byte little-endian test address space, not the MCU address map. Effective addresses wrap modulo 2^32 before the bounds check. Differential results only cover cases whose accesses are in bounds: out-of-bounds behaviour is deliberately not compared (the Python decoder raises, while the C candidate sets a fault flag and continues); that C fault behavior is not otherwise verified. Tests use in-bounds addresses and model bytewise unaligned accesses without hardware traps; they do not establish actual alignment, fault, concurrency, peripheral, or memory-map behavior. The active registers are supplied at continuation entry, not reconstructed from original startup. No claim covers the provider, writer, or a firmware build.

`test_tail_address.py` separately checks the original AUIPC/ADDI at `0x13064`: its PC-relative address is `0x2000c694`, not `0x2000a694`. It checks the static address and selected instruction mutations only, not execution of the writer or its provider.

Run offline on Windows with Python 3.9+ and Visual Studio 2022 Build Tools installed at the path in `test.py`:

```
python experiments/v4160-settings-130a2-readable-next/test.py
python -O experiments/v4160-settings-130a2-readable-next/test.py
```

The script compiles C11 and C++17 in `/Od` and `/O2`, with a 60-second timeout for each compiler subprocess. All compiler outputs and temporary files are confined to this directory. It compares full RAM, restored registers, tail PC and ordered memory accesses for 413 deterministic states per build, including stack/data overlaps. It checks candidate mutants for the mask, store address, stored constant, restore order, and tail target, and all 416 single-bit mutations of the 52-byte BIN region; unsupported mutations are rejected, not interpreted as general instructions. The initial `ra` is injected but overwritten by the stack restore, as in the instruction stream.
