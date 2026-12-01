# v4.1.60 source build vs original BIN (2026-12-01)

Rebuilt the v4.1.60 image from the C/C++ source tree and compared it byte-for-byte against the
original decoded firmware.

## Result: byte-identical

- Original `ID-2966-V4.1.60-decoded.bin` — sha256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, 76800 bytes.
- Freshly built `NOT-FLASH-VALIDATED-v4160-source-c.bin` (and `-cpp.bin`) — sha256
  **`0ee64183…`**, identical hash; `cmp` reports no differences. Builder reports `"passed": true`.

Build command (reproducible, offline, no downloads):

```
export TSL9_LLVM_BIN=".../ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python scripts/build-v4160-source-candidate.py --tool-dir "$TSL9_LLVM_BIN" --out <new-dir>
```

Toolchain: Android NDK r27 LLVM (`clang`, `ld.lld`, `llvm-objdump`), RISC-V (CH32V208, RV32IMAC).

## Source coverage of the 76800-byte image

| Category | bytes | share |
|---|---|---|
| Compiled + linked from C/C++ source | 73,672 | 95.93% |
| Carried as opaque original bytes (payload spans) | 3,128 | 4.07% |

Opaque spans (original bytes spliced in, not compiled from reconstructed source):
- `0x14056..0x14C8A` — 3124 bytes (the large command-dispatcher region)
- `0x1A69C..0x1A6A0` — 4 bytes

## Honest limitations (reported by the builder)

- `semantics_recovered: false`, `hardware_validated: false`, `flashable_proved: false`.
- `resident_rom_still_undefined_in_strict_link: true` (BLE-stack/ROM externs unresolved under
  strict link).

Byte-identical reproduction does **not** prove semantic equivalence or flashability. It is
achieved by (a) 95.93% of the image compiling from reconstructed source to the same machine
code, plus (b) the 4.07% opaque spans being carried verbatim. Artifacts are deliberately named
`NOT-FLASH-VALIDATED` / `NOT-FLASHABLE`.

All work is offline static analysis; the BIN was never executed and no hardware was accessed.
