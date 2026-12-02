# Narrow offline symbolic TX + conditional RAM check

**Partial implementation:** this does not build the requested full co-link. It independently compiles and links the actual symbolic TX source and actual conditional RAM storage source, using the existing `v4160-symbolic-tx-conditional-ram-next` approach. It compares the linked 280 TX bytes to a fresh in-memory read of the full 76800-byte stock BIN only after checking its SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The BIN maps from address `0x8000`. A truncated or mutated BIN is rejected before comparison; a mutated TX byte is rejected by the comparison.

The verifier checks TX relocations, the global RAM symbol and its NOBITS owner at `0x2000b18c`, size 2124, and absence of PT_LOAD. Actual linker negative controls cover missing, wrong-name, undersized, misplaced and duplicate storage. Input files are hashed before and after; this cannot detect transient changes restored during a run. Do not run concurrently with writers to those files. This is not a flashable image, nor proof of physical RAM ownership or runtime behavior.

**Not implemented:** stock aggregate co-link, 85 dispatcher fragments, separate four-byte BIN defaults, whole-image gap/overlap and symbol-owner validation, dispatcher witnesses and fragment-mutation controls. The TX mutation above is not a dispatcher-fragment mutation. No full-image comparison or integration claim is made.

On Windows with the existing NDK LLVM tools, from the repository root:

```powershell
$here = (Resolve-Path experiments/v4160-full-symbolic-tx-next).Path
New-Item -ItemType Directory -Force "$here/tmp" | Out-Null
$env:TEMP = "$here/tmp"; $env:TMP = "$here/tmp"; $env:TMPDIR = "$here/tmp"
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python -I -B experiments/v4160-full-symbolic-tx-next/verify.py --tool-dir $llvm
python -I -OB experiments/v4160-full-symbolic-tx-next/verify.py --tool-dir $llvm
```

Both commands passed for C11 and C++17. Python `-O` tests verifier behavior; the compiler profile remains `-Oz`. Work directories and subprocess temporary files are placed inside this experiment and work directories are removed afterward. No network or device is used.
