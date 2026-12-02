# Offline selected-link TX reconstruction

`tx.c` is derived from `experiments/tsl9-tx-whole-inline/tx.c`; it adds C linkage and the three global symbol bindings from the aggregate TX owner. It is a fixed-PC naked instruction reconstruction, not a callable C implementation. The AUIPC immediate and other fixed instruction operands are not symbolic proof of runtime addresses.

`verify.py` invokes `scripts/build-compact-source-layout.py` for a fresh C11/C++17 baseline in an automatically deleted system temporary directory (the existing baseline script requires an output outside the repository). It checks the pinned 76,800-byte decoded BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. In a private aggregate copy it converts the existing entry definition to undefined, preserving its eight external relocations, then removes the 280-byte `.text.tsl9_tx_composite` section with llvm-objcopy. It compiles the replacement, places it at `0x8a56`, and relinks the entire selected diagnostic layout. It checks all selected addresses and bytes, the three legacy global symbol values, sizes and bindings, section overlap/coverage, and absence of PT_LOAD. No formal source, BIN, index or device is modified.

Run (NDK LLVM as installed on this machine):

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python -I -B experiments/v4160-tx-selected-overlay-next/test_ram_address.py
python -I -B experiments/v4160-tx-selected-overlay-next/verify.py --tool-dir $llvm
```

Observed for **each** language: 6,266 selected sections, 73,672/73,672 selected bytes match BIN; 93 bytes differ from the baseline, all inside `[0x8a56,0x8b6e)`. Strict linking without witnesses fails with exactly six named dependencies. The baseline has seven: the replaced composite's `__tsl9v4160_data_2000b18c` relocation is absent from the fixed-immediate reconstruction. Diagnostic linking supplies numeric witnesses for the remaining six. Four instruction/branch mutations compile and link but are rejected by the BIN byte check, with changes confined to TX. The three original global symbol metadata records match and all three linked symbols belong to the replacement section. A same-address absolute-symbol mutation leaves the selected bytes unchanged but is rejected by the ownership check. The eight external entry relocations are compared before and after stripping by owner section, offset, type and addend, ignoring unstable symbol indices; the stripped entry must be uniquely undefined. Flipping one actual stripped-object relocation addend is rejected by that same check. This is a projection of the eight entry references, not an audit of every relocation. No PT_LOAD is emitted.

## Limits

The selected layout excludes `[0x14056,0x14c8a)` and `[0x1a69c,0x1a6a0)` and is not a whole firmware comparison. The numeric witnesses and existing 72 candidate aliases are assumptions, not independently proved runtime bindings. Exact selected bytes and entry relocations do not establish complete external entry enumeration, executable memory layout, ABI, behavioral equivalence, dynamic reachability, original source, provenance/signature, safety or flashability. The AUIPC/ADDI pair at `0x8ad6`/`0x8ada` is decoded as `0x2000b18c` at this placement; changing the ADDI immediate is rejected. Decoder tests cover signed 12-bit offsets, 32-bit wrap, PC dependence and invalid opcodes/registers. This fixed immediate is not a symbolic relocation, so it does not follow a moved target and is valid for the tested placement only. Mutation tests are limited controls, not exhaustive. The reconstruction is not executed; no image, device interaction, commit or push occurs.
