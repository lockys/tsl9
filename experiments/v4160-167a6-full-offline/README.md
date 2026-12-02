# 0x167a6 offline original-address link

This compiles the actual `src/native/receive/state_controls.c`, checks its manifest SHA-256, and uses the `state-controls` profile's C and C++ flags from `src/source-build-manifest.json`. The existing NDK Clang/LLD paths in the script are host-specific. The 76,800-byte v4.1.60 decoded BIN is pinned by SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, with flash base 0x8000.

Thirteen original-address sections cover [0x167a6, 0x16858), including the 0x16846 epilogue. Their linked addresses, lengths and bytes are checked and concatenated; all 178 bytes match the pinned BIN in both modes. Exact object relocation inventory rejects unexpected symbols, types, addends and duplicates. All ten linked branch/JAL targets are independently decoded: external JALs at 0x167d4 → 0x155d0 and 0x16810/0x16836 → 0x1798a use numeric linker witnesses, not linked implementations. Internal targets are linked to their actual sections. The JSON output lists the regions and edges.

Target decoding precedes the byte comparison, so a wrong witness is rejected specifically as a wrong decoded target. Tests also exercise negative JAL and branch displacements, wrong JAL rd and wrong offsets, an omitted epilogue, absent witnesses, and mutation of bytes in the actual temporary linked ELF before rereading it. Temporary objects and ELF are removed; the ELF has no PT_LOAD and is not a firmware image. This proves only this static byte window and relocation destinations, not execution, external function semantics or device behavior.

## Observed build provenance

The following are measurements of the local inputs used for this run, **not trusted pins**: the script does not authenticate or enforce the manifest or tool hashes. The source hash is checked against the local manifest, which is not independently authenticated.

- Manifest `src/source-build-manifest.json`: SHA-256 `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`.
- Source `src/native/receive/state_controls.c`: SHA-256 `6b5069aec131320a9c5ed016dd304071273943aa772b18947bcedd92396a5efb`.
- NDK 27.1.12297006 `clang.exe`: SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`; Android (12285214, based on r522817b) clang 18.0.2, LLVM revision `d8003a456d14a3deb8054cdaa529ffbf02d9b262`, target `x86_64-w64-windows-gnu`.
- Same NDK `ld.lld.exe`: SHA-256 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`; LLD 18.0.2 (compatible with GNU linkers).

Compiler flags shared by both modes: `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -Oz -mllvm -enable-machine-outliner=never -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -mno-relax -ffunction-sections -fdata-sections -Wall -Wextra -Werror`, followed by mode flags and `-ffixed-x1` through `-ffixed-x9`, then `-ffixed-x16` through `-ffixed-x31` (each flag separately). C mode flags: `-x c -std=c11`; C++ mode flags: `-x c++ -std=c++17 -fno-exceptions`. Compilation additionally uses `-c <source> -o <object>`. Linking uses `--no-undefined --no-relax -T <script> <object>`, one `--defsym=<name>=<address>` per witness, and `-o <output>`.

Run from repository root (normal and optimized Python):

```
python -B experiments/v4160-167a6-full-offline/existing_link.py
python -B -O experiments/v4160-167a6-full-offline/existing_link.py
python -B experiments/v4160-167a6-full-offline/test_existing_link.py
python -B -O experiments/v4160-167a6-full-offline/test_existing_link.py
```
