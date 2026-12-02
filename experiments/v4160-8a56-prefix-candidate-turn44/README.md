# 0x8a56 prefix candidate (static only)

Assuming the fixed BIN is mapped at 0x8000 and 0x8a56 is an instruction boundary, the entire requested half-open prefix is **four bytes**, `[0x8a56,0x8a5a)`: `9307f040`, RV32 `addi x15,x0,1039`. The first transfer at 0x8a5a is `63e9d710`, `bltu x15,x13,+274` (target 0x8b6c, fallthrough 0x8a5e), taken when unsigned `1039 < x13`; it is excluded from the candidate. No prologue, memory access, frame or stack change occurs in this prefix. The prologue in the formal source begins at the fallthrough, beyond the selected boundary.

`candidate.c` is an isolated ISO C state transformation, **not** a callable firmware replacement: all 32-bit entry registers are opaque caller-provided state; x15 becomes 1039, others remain unchanged, including sp and ra. x0 is assumed architectural zero. Pointers and external frames are not dereferenced or inferred. The model object must be valid and separate from target memory; its host write is not a target memory write. No branch, return, reachability, ABI, fault, timing, concurrency or whole-function equivalence is claimed. It is not compiled or executed.

The discovered formal unit is `src/native/receive/transport_frame.c`, `tsl9_filter_external_8a56`, listed in `src/source-manifest.json` and `src/source-build-manifest.json`. Its source expresses a 1039 register value followed by `bltu a5,a3` with a branch relocation to `tsl9_transport_bare_return_8b6c`. The BIN also decodes as `bltu x15,x13`; matching source and decoded mnemonics does not establish compiler or source/BIN equivalence. C register allocation and code generation are not established. An earlier version of this note incorrectly decoded funct3 6 as `bgeu` and claimed the branch conditions differed; that was a decoding error. The candidate is a state-model hypothesis for the BIN prefix only, not a formal-source patch.

`probe.py` independently decodes the bytes, checks exact source node and fixed full-file hashes before and after, including failure paths, and reports static evidence only. Snapshots are non-atomic and cannot detect transient modification restored between reads. CLI always emits `passed: false` and exits 1; arguments are rejected. `test_probe.py` tests semantic bit flips independent of hashes, source mutation, post-read on errors, and CLI behavior. No target, compiler, hardware, or other files are executed or modified.

Run with indexed Python:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a56-prefix-candidate-turn44 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a56-prefix-candidate-turn44 -v
```
