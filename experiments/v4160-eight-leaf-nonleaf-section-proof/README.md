# Allocated executable section observation — not approval

This is a new, narrowly bounded policy, not a full object delta or a source-build proof. `passed` is always false and the observation command always exits 1, including when its four case observations pass. It does not approve a build, placement, firmware image or execution. No hardware or firmware is executed.

The eight SHA-256 pins are fixed identity pins copied from `v4160-eight-leaf-object-delta/diagnose.py`, not evidence of provenance. For each seven/eight C/C++ unplaced/alias pair the policy selects every section with both SHF_ALLOC and SHF_EXECINSTR, rejects duplicate names across *all* sections, and requires one-to-one matching names and exact `(type, flags, size, alignment, raw bytes)` for every non-10408 selected section. A missing, additional, or changed section fails; no observed difference is automatically authorized. Selected special/non-PROGBITS sections are rejected rather than treated as raw data. Section table bounds, ordinary indices, null section, string table type, and ELF32 little-endian RISC-V ET_REL header including e_flags=1 are guarded. This is not a general hostile-ELF validation or proof of other header fields.

The independent target policy is `.text.tsl9_state_leaf_entry_10408`, type 1, flags 6, alignment 2: seven must be exactly six bytes `03c521058280`, eight exactly ten raw ET_REL bytes `37050000034505008280`. The constants are specified separately from this run's inventory: `v4160-10408-split-proof/proof.py` checks the six bytes against its pinned old reference image and checks the ten bytes in a separate leaf object. The latter bytes contain unresolved relocation fields, not final linked code. That earlier proof is cited as an observation, not rerun here or adopted as provenance. A mismatch is recorded as failure, never self-approved.

The reused `elf32.py` is read once, SHA-256 checked before execution, and trusted as code; this policy adds checks but does not establish its adversarial completeness. The parser also examines symbols/relocations for structural validity; successful parsing or this section comparison does **not** prove their identities, relocation semantics, provenance, non-executable sections, full delta, or linked behavior. Input files are each read once into memory, then hashed and compared from those same bytes. Pins protect identities, not source ownership. There is no filesystem lock or atomic multi-file snapshot: concurrent writers can cause failure or a mixture of individually pinned versions; this result assumes the fixed pinned files and trusted parser source are not maliciously substituted and should not be interpreted as concurrency control.

Tests mutate copies of each of the four current real eight-leaf ELF byte arrays, never object files: nonleaf byte, flags, duplicate name, missing selected section, target byte, bounds, and input pin; each must fail with its exact intended guard. Mutations bypass the identity pin only when testing the observation guard itself. These tests are not exhaustive parser fuzzing.

```sh
python -B experiments/v4160-eight-leaf-nonleaf-section-proof/proof.py
python -O -B experiments/v4160-eight-leaf-nonleaf-section-proof/proof.py
python -B experiments/v4160-eight-leaf-nonleaf-section-proof/test_proof.py
python -O -B experiments/v4160-eight-leaf-nonleaf-section-proof/test_proof.py
```

Current normal and optimized observations: all four pairs have 6,214 matching nonleaf sections and the target policy matches; each proof invocation exits 1 with `passed: false`. The mutation tests pass in both modes. No output files or build artifacts are required.
