# D472 formal-profile feasibility (offline, bounded)

This experiment compiles the unchanged pure-C candidate `../v4160-d472-pic-pure-c-turn7/leaf.c`, not the full formal translation unit. It selects the actual `state-leaf-reads` unit and its `queue-consumer-a0-a5` C11 and C++17 flag lists from the pinned `src/source-build-manifest.json`; no PIC, code-model, or other optimization flags are appended. Only `-c`, input and output paths are added. It independently links the `.leaf` section at nominal address `0xd472` with LLD `--no-relax`, then validates the linked ELF with the pinned prior experiment's bounded ET_EXEC validator, requires exactly one global default-visibility `leaf` function symbol at `0xd472` covering the complete section, and compares the **whole** linked section to the pinned decoded reference `[0xd472,0xd47c)` (image base assumed `0x8000`).

`witness = 0x2000bf62` is an **artificial absolute linker symbol**, not a formal definition or provenance of a real C object. The same object is also linked with `witness + 2` (`0x2000bf64`) as a sensitivity control. This is not a formal full-image link or an integration proposal.

## Recorded local result

`result.json` is an unchecked historical saved run from Android NDK Clang/LLD 18.0.2; the tests validate a fresh run, not this file. Both C11 and C++17 produced:

| case | complete linked bytes | reference match |
|---|---|---|
| reference | `17f5ff1f035505af8280` | — |
| nominal artificial witness | `37c50020035525f68280` | false |
| artificial witness + 2 | `37c50020035545f68280` | false |

Thus this particular isolated candidate does **not** match under the exact recorded formal flags. This does not prove no pure-C implementation can match. The previous PIC result used different compiler flags and cannot establish formal-profile feasibility.

## Replay

```
python -B experiments/v4160-d472-formal-profile-feasibility/probe.py
python -B experiments/v4160-d472-formal-profile-feasibility/test_probe.py
python -O -B experiments/v4160-d472-formal-profile-feasibility/test_probe.py
```

The probe prints JSON and intentionally exits 2 with `INCOMPLETE_FAIL_CLOSED`, even if all local comparisons matched. An input/tool/compile/link/validation error prints `ERROR_FAIL_CLOSED` and exits 1. Consumers must inspect status and cases; interrupted processes need separate handling. Tests cover formal-unit/file guard mutations, synthetic leaf-symbol identity mutations, missing-tool failure, and actual compiler/link results. The compiler tests require the pinned Windows tools. `TSL9_NDK_BIN` may name their directory; only the pinned executable SHA-256 values are accepted. The result includes flags, hashes and versions. Temporary outputs are removed; no historical experiments, formal files, or reference files are written.

## Limitations

This probe executes the hash-pinned `../v4160-d472-pic-pure-c-turn7/verify.py` as a Python module to reuse its `elf()` validator; it does not run that verifier's `main()`. Replaying the prior verifier independently requires additional historical inputs and tools and is not established by this experiment. A matching digest is an identity check, not a trust or provenance guarantee; review the pinned code and its source before running it.

The ELF validator checks section placement, RX mapping, mapping symbols and related bounds, not all ELF semantics; this experiment does not validate ET_REL relocations or the final program. The artificial linker assignment does not establish object ownership, RAM layout, effective type, lifetime, volatility, runtime safety, ABI/callers, original toolchain, or full image equivalence. Exact profile flags on an isolated leaf are not proof that compiling the entire formal translation unit has the same outcome. Local hashes detect changes, not trustworthy origin; tool dependencies and resource headers are not pinned, and checks are not atomic against races. Only compilation/linking and host-side inspection occur: no target execution, emulation, installation, or flashing. The scripts make no explicit network requests, but paths, temporary directories, tool dependencies or filesystem services could be network-backed; they do not enforce network isolation.
