# Platform provider carriers: bounded local evidence

**The currently supplied carriers do not close the40000 provider dependency.** This is a source-bound result about22 decoded update BINs and two explicitly inventoried local directories, not proof that no suitable library exists anywhere on this PC or elsewhere. No provider, native/model source, firmware BIN or canonical definition is generated.

## Observed carrier coordinates

All22 files match the saved export catalog by name, size and SHA-256 (1,433,600B total). Their analysis bases are decoded independently; file length is used only after these checks:

- The first instruction is `JAL x0`; its immediate identifies the reset's actual file offset.
- Two original MRET stubs are at reset+138/reset+142. The vector word at file40 minus the actual second-stub offset yields the base, and agrees with header word38.
- Original own AUIPC/ADDI pairs produce GP20004000, SP20010000 and MTVEC=base+38; the initializer is inside the same carrier.
- The original reset's last `JAL x0` at reset+134 independently targets40000 in every file.

| Carrier group | Count | Confirmed analysis window |40000/table40034 represented? |
|---|---:|---|---|
|BOOT: IDs2349/2492/2580/2815, each12,288B|4|1000..4000|No identified mapped segment|
|Runtime, each76,800B|16|8000..1AC00|No identified mapped segment|
|Runtime: IDs2873/2914, each77,824B|2|8000..1B000|No identified mapped segment|

These are model coordinates supported by original header/vector/startup relationships. They do not prove actual installed Flash/ROM placement, a physical chip SKU, arbitrary aliases, or an omitted update-slot remainder. Relocating a BOOT/application file to40000 merely because it fits would violate the source coordinate evidence and would not supply a true platform implementation. No undocumented compressed/embedded segment has been identified; exhaustive arbitrary-encoding discovery is not claimed.

Current actual C/C++ ET_REL artifacts are pinned to the residual-callbacks full-stage receipt SHA `be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29`. Both have640 allocations/8107 RELA/31 named trueUND. `__tsl9v4160_rom_entry` remains undefined, NOTYPE/size0; its genuine direct reference is reset18730. No current allocation covers40000. A numeric witness's address binding is not an implementation.

## Existing candidate SDK material

The explicitly inspected directories are the export `BINs/` and `apk-analysis/tsl9-function-hardware/hardware/`, immediate files only. The latter has headers, C source and reference artifacts, but no `.a/.lib/.hex/.elf/.o/.bin/.so/.dll` library candidate. No full-volume, cache or repository search was performed. No earlier PE/APK resource scan was repeated.

The saved official header `wchble_rom.h` is SHA `fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e`, manifest-pinned to openwch/ch32v20x commit `baef0054588f4826548429ff4e7a9257d752ef2f`. Its exact local source lines are retained in JSON:

- Lines4–14: V1.40,2024/01/02, candidate CODE40000..6FFFF and mesh4E000..6FFFF; it names `wchble_rom.hex`/`wchble_rom_mesh.hex`.
- Lines2713–2725: default base40000, UUID=base+8, function table=base+34, RAM base20000000, RAM max4000, indirect `BLE_LIB_JT(n)` loads. `LIB_FLASH_MAX_SIZE=40000` is a header constant, not an actual segment/file manifest; its256KiB value is not silently substituted for the192KiB CODE comment.

All22 application/BOOT carriers contain the text marker `CH32V20x_BLE_LIB_V1.3`. It is an embedded application label, **not a measurement of the resident's actual body/version/table**. Neither this label nor the candidate V1.40 header proves compatibility. The symbolic name `rom_entry` likewise does not prove immutable hardware mask ROM; a separately placed library region is a candidate explanation.

## Real closure path

1. Supply a legitimately available same-target resident artifact or separately authorized device readback with immutable provenance and explicit mapped segments. A compatible official library is an alternative only after version, ISA and contract compatibility are proved; this task acquires nothing.
2. Verify actual entry40000, UUID40008, table40034 and each used slot. Every relevant target needs true executable storage or a genuine imported provider, plus startup/low-RAM/callback/IRQ requirements—not a numeric ABS, stub, guessed C prototype or another version's bytes.
3. Integrate those true segments/providers with an explicit linker/placement contract and preserve existing storage/semantic-relocation/canonical gates. A Runtime-only update can intentionally depend on an installed resident, but must state and validate that platform dependency; it need not pretend to be a self-contained whole-chip image.
4. Hardware identity, installed compatibility and OTA/recovery acceptance require their own authorized physical evidence. Current source coverage and synthetic host models do not establish them.

## Replay

```powershell
python -B apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/provider-carriers/inspect.py --check
```

The checker only parses the22 exact files, saved metadata/header, two immediate-directory inventories and actual existing ELF. Header bytes/hash are retained; ASCII identifiers are parsed without assuming its mixed comment encoding is UTF-8. No disassembler/compiler, target, emulator, network, hardware or ROOT/D write is invoked. `passed` means the bounded evidence/checker is consistent; `provider_dependency_closed=false` and `OTA_ready=false` remain explicit.
