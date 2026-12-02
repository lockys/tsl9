# Offline symbolic TX selected-source overlay

This experiment builds the existing real compact selected-source aggregate in a temporary directory, removes its 280-byte TX composite owner while preserving its eight incoming relocations, and links the separately compiled `tx.c` reconstruction in its place. It does not splice bytes from the BIN. The C11 and C++17 builds use the exact common formal profile read from `src/native/tx_candidate/verify.py` (including `-Oz`); the C++ build also uses `-fno-exceptions`.

Run offline with the existing NDK LLVM tools:

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python -I -B  experiments/v4160-tx-symbolic-overlay-next/verify.py --tool-dir $llvm
python -I -OB experiments/v4160-tx-symbolic-overlay-next/verify.py --tool-dir $llvm
```

Both commands passed for both languages. Python `-O` does not alter the compiler optimization profile. The verifier checks the 76800-byte BIN's SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, the exact 73672 selected addresses and bytes, unchanged non-TX bytes, all three entry/return symbol metadata and ownership, all eight incoming relocation projections, and absence of PT_LOAD. The new TX matches the pinned BIN; 93 selected bytes differ from the old TX baseline, with no differences outside TX.

The fresh TX ET_REL must contain exactly `R_RISCV_PCREL_HI20` at offset `0x80` against undefined `__tsl9v4160_data_2000b18c` and `R_RISCV_PCREL_LO12_I` at `0x84` against the local HI anchor. After linking at `0x8a56`, the actual AUIPC/ADDI pair at `0x8ad6` decodes to `0x2000b18c`. The exact strict-link unresolved set is:

- `__tsl9v4160_data_2000b18c` = `0x2000b18c`
- `tsl9_boot_resident_40000` = `0x40000`
- `tsl9_incoming_external_14056` = `0x14056`
- `tsl9_input_state_decoders_static_data_1ab48` = `0x1ab48`
- `tsl9_record_field_transitions_static_data_1a078` = `0x1a078`
- `tsl9_registered_callbacks_static_data_1a638` = `0x1a638`
- `tsl9_settings_default_data_1a69c` = `0x1a69c`

These are numeric diagnostic witnesses, not proven providers. A separate strict link with only RAM missing must fail specifically for that symbol. Negative controls alter an actual object relocation, an incoming RELA addend, symbol ownership while preserving bytes, a RAM witness, and four instructions; each is rejected by its relevant check. All generated objects and diagnostic ELFs live in an external temporary directory and are removed afterward.

This is a fixed-placement, offline comparison, not a flashable image or a callable implementation. It makes no claim about runtime behavior, full firmware correctness, or actual ownership or validity of the RAM address. No device or network access is involved.
