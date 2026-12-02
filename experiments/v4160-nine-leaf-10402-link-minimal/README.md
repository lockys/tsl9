# 10402 linked leaf: minimal positive paths

Offline only. `probe.py` checks the pinned source-prep SHA-256 and extracts its literal `LEAF` using AST without executing it. It checks the LEAF and reference BIN hashes, writes a temporary source and linker script, then invokes NDK clang and LLD for C11 and C++17. It reads each actual linked ELF section and symbol and compares the six section bytes to the pinned BIN window. Temporary compiler outputs are removed.

Replay from the repository root (use `--ndk-bin PATH` if the NDK tools are elsewhere):

```text
python experiments/v4160-nine-leaf-10402-link-minimal/probe.py
python -O experiments/v4160-nine-leaf-10402-link-minimal/probe.py
```

The linker script explicitly assigns the leaf to an RX PT_LOAD using `PHDRS` and `FLAGS(5)`. LLD's implicit segment can be RWX (flags 7), which the guard rejects; RX must be fixed in the linker script, not by changing the reference or weakening checks. The section mapping checks cover the actual linked target, not the whole ELF. Nonempty PT_LOAD alignment and congruence, and file overlaps from other file-backed sections (including non-ALLOC), are checked. Local tools are untrusted and their output is checked; successful compiler and linker invocations must have empty stdout and stderr, with a 120-second timeout. The entry symbol is specified explicitly to avoid an LLD missing-entry warning.

Run fresh C and C++ linked-ELF in-memory mutation tests with `py -3 experiments/v4160-nine-leaf-10402-link-minimal/test_probe.py` (or `python`), and repeat with `-O`. These tests do not consume saved outputs or execute target code. `normal.json` and `optimized.json` are historical outputs, not current evidence. The probe intentionally exits 1 with `passed: false`: ET_REL/relocations, missing or wrong witness, wrong GP, full mapping, provenance, and runtime behavior remain unverified.
