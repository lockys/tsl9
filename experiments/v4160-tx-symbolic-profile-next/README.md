# Offline symbolic TX relocation experiment

`tx.c` is a copy of the selected-overlay reconstruction with only the fixed AUIPC/ADDI pair replaced by a PC-relative symbolic pair. This is an isolated experiment, not an integration or a callable implementation.

Run with the existing NDK LLVM directory (outputs are temporary):

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python -I -B  experiments/v4160-tx-symbolic-profile-next/verify.py --tool-dir $llvm
python -I -OB experiments/v4160-tx-symbolic-profile-next/verify.py --tool-dir $llvm
```

Both runs passed with C11 and C++17 using the exact common flags from `src/native/tx_candidate/verify.py`. Python `-O` tests the verifier with assertions disabled; the compiler profile remains `-Oz`. The actual ET_REL has exactly two relocations: HI20 at section offset `0x80` against undefined `__tsl9v4160_data_2000b18c`, and LO12_I at `0x84` against the local HI20 anchor. Strict linking without that symbol, including with a differently named provider, fails for the expected symbol. A diagnostic `--defsym` value of `0x2000b18c` and placement at `0x8a56` produce all 280 original bytes, SHA-256 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`. Wrong address, changed linked byte, and changed relocation type controls are rejected. The original BIN is checked for size 76800 and SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` before comparison.

The numeric address is only a diagnostic witness: its ownership and validity as a constant address remain unproven. Byte equality at one placement does not establish runtime behavior, full-firmware correctness, safe relocation to arbitrary addresses, or flashability. No device access or integration is performed.
