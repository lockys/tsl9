# TX split-symbol compatibility (offline)

`tx.c` retains the fixed-PC symbolic TX reconstruction and projects the 13 global functions from the saved candidate/unplaced split aggregates onto one section, not symbols extracted from the firmware BIN. The candidate also has the reconstruction's own global `tx_study`; the split aliases are not separate input sections. This is not a callable implementation or full-graph replacement.

Run with the existing NDK LLVM toolchain, from the repository root:

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python -I -B experiments/v4160-tx-split-symbol-compat-next/verify.py --tool-dir $llvm
python -I -OB experiments/v4160-tx-split-symbol-compat-next/verify.py --tool-dir $llvm
```

Both commands passed with C11 and C++17. Python `-O` checks verifier behavior; the compiler profile remains `-Oz`. The verifier calls `survey_tx.py` against its four SHA-256-pinned saved aggregates (override with `--baseline`), projects each saved split-aggregate symbol through its mapped section start, and compares name, offset, size, ELF binding/type and visibility to the compiled candidate ET_REL. It validates the complete set of defined global and weak exports across all sections, including the section, offset, size, binding/type and visibility of `tx_study`. All four projections agree. It also checks each linked alias, HI20/LO12 relocations and the actual separately compiled conditional RAM object. A strict isolated link places TX at `0x8a56` and the NOBITS RAM reservation at `0x2000b18c`; all 280 TX bytes equal the actual size- and SHA-256-pinned BIN slice (slice SHA-256 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`). No PT_LOAD is emitted.

For each language, compiled alias offset, size and name mutations, an unexpected weak export, an extra export in another section, and altered `tx_study` visibility are rejected by the projection check. Real linker invocations reject missing RAM, duplicate RAM, duplicate TX, and a synthetic relocation against a missing alias. The synthetic reference is not an incoming aggregate relocation and does not establish that actual aggregate callers resolve. Temporary generated files stay in this directory and are removed. Principal inputs are hashed before and after; this does not rule out transient changes or concurrent writers. The survey independently validates aggregate, layout and parser pins.

This is an isolated compatibility and byte comparison, not runtime behavior, physical RAM ownership, full firmware integration or graph equivalence. Fixed-offset internal instructions and relocation ownership outside this isolated link are not proven. The RAM section is only a conditional reservation; the output is not flashable.
