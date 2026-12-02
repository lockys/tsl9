# One real caller: strict placed offline diagnostic

`placed_one.py` is a separate, narrower follow-up to the existing partial `verify.py`; it does not overwrite or supersede that experiment's files. It extracts the original caller and its relocation from each pinned saved aggregate, projecting the old TX symbols undefined before extraction. It compiles the existing split symbolic TX and conditional RAM providers, links them with the caller at synthetic fixed addresses using `--no-undefined --no-relax`, and verifies section-backed target ownership, decoded JAL, caller bytes and TX bytes against the pinned original BIN. It checks the TX RAM relocation and the input RAM provider's NOBITS type, size, alignment and symbol metadata, then checks the linked RAM section's type, address and size and its section-backed provider symbol. It uses the relocation and mutation helpers from `strip_tx_probe.py`.

Run from the repository root on the configured Windows toolchain:

```
python -B experiments/v4160-tx-real-callers-next/placed_one.py
python -OB experiments/v4160-tx-real-callers-next/placed_one.py
```

Both commands passed in this environment for all four saved C/C++ aggregates. The original caller relocation is offset 4, type 17, addend 0, to `tsl9_filter_external_8a56`. The linked caller bytes are `9305000bef407ff2`, and its JAL at `0x13b30` decodes to `0x8a56`; both the eight caller bytes and 280 TX bytes match the pinned BIN. These are actual linker results, not runtime execution.

Controls: omitting TX or RAM caused the respective undefined-symbol linker error. Moving the real TX provider to `0x8a58` and changing the original caller relocation addend to aligned +2 each linked successfully and produced a destination of `0x8a58`. Both outputs were passed to the same validator used for the positive link and rejected specifically for `decoded linked JAL destination`, not by the linker.

The four inputs are **saved aggregates**, not fresh builds. This tests one isolated caller edge, not substitution into the aggregate or preservation of its other callers and sections. The isolated fixed address layout is synthetic, not a complete firmware link. This does not establish runtime behavior, firmware integration, memory safety, or flashability. Temporary build files are created in the system temporary directory, outside the repository. No original BIN or pre-existing file is modified.
