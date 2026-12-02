# Symbolic TX with conditional RAM reservation

This offline diagnostic compiles the actual `experiments/v4160-tx-symbolic-profile-next/tx.c` and `src/native/tx_candidate/conditional_storage.c` independently, then links their actual objects. It uses the existing TX compiler profile, C11 and C++17, `--no-undefined --no-relax`, TX at `0x8a56`, and a `NOLOAD` RAM section at `0x2000b18c`. Generated files live only in a temporary directory here and are removed. Input hashes are checked before and after; this detects persistent input changes, but cannot exclude a concurrent transient change-and-restore. Do not run concurrently with writers to these inputs.

Run on the existing NDK LLVM toolchain:

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python -I -B experiments/v4160-symbolic-tx-conditional-ram-next/verify.py --tool-dir $llvm
python -I -OB experiments/v4160-symbolic-tx-conditional-ram-next/verify.py --tool-dir $llvm
```

Both runs passed in both languages. The linked TX section is 280 bytes and matches the previously pinned original SHA-256 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`; this is a digest comparison, not a fresh BIN read. The object has the expected HI20/LO12 relocations. The actual storage symbol is a global, default-visibility object of size 2124, defined in the actual NOBITS input section and linked `.ram` at `0x2000b18c`. There are no PT_LOAD segments. Actual linker invocations reject missing and incorrectly named providers, an undersized provider, misplaced storage, and a duplicate definition. The latter two placement/size contracts are enforced by linker assertions. Python `-O` tests the verifier, not a different compiler optimization; the compiler remains `-Oz`.

This is a **conditional linker reservation**, not evidence of physical RAM ownership, initialization, exclusivity, runtime correctness, or firmware integration. It is not a flashable image and does not access a BIN, device, or network. Matching a prior digest depends on that prior pin's provenance and does not establish whole-firmware correctness.
