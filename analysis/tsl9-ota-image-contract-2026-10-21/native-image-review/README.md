# Native image and OTA packaging boundary

The analysis passes, but **the current native stage is not ready for an APK/BOOT image formatter**. No BIN, objcopy output, firmware execution, emulator or hardware operation is produced. The inspected actual stage is `finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json`, SHA-256 `19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45`.

## Existing ELF is not a complete release image

The integrated object is ET_REL with8107 RELA and23 true named UND. The strict link has failed and no strict executable exists. `ADDRESS-WITNESS-ONLY.elf` is ET_EXEC, entry8000, because a separate linker script supplies those23 names as ABS numeric obligations. In particular ROM entry40000 has no corresponding resident section or original resident carrier. Fourteen unresolved numeric addresses already lie within captured storage (ten code, four RO), while nine are outside admitted storage; this does not make their canonical contracts implemented. The report enumerates each address and owner instead of treating all23 as missing machine bodies.

Exporting the unlinked object would also be incorrect:15 captured sections differ from their original final bytes before relocation, totalling2155 changed bytes. The report lists them. Source-correct relocation placeholders and relative expressions are not already final flash bytes.

## Section coverage differs from loader coverage

Every one of the650 non-RAM admitted sections in the witness matches original source at its exact VA:74726 bytes. The original ID2966 runtime is76800 bytes `[8000,1AC00)`, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. There are31 **unrepresented native-source intervals**, totalling2074 bytes; their original bytes do exist in the retained source file. This is not a functionality percentage.

The actual flash PT_LOAD ranges are:

| VMA=LMA interval, end exclusive | File bytes | Flags |
| --- | ---: | --- |
| `[8000,8004)` | 4 | R/X |
| `[8038,8180)` | 328 | R |
| `[8180,19CA6)` | 72486 | R/X |
| `[19CA8,1ABE0)` | 3896 | R |

These segments contain1988 bytes between admitted sections. All1988 are actual zero bytes in the witness, and1782 differ from the original source at the same VA. For example, `[81CA,81DE)` has20 differing padding bytes; `[114E2,119C8)` has1170 differences. The GATT callback-record gap at19DF9..19E08 includes a differing pointer at19E00. Loader padding must not be counted as reconstructed source.

The remaining86 bytes are not covered by any file-backed LOAD:52 bytes at8004..8038,2 at19CA6..19CA8 and32 at1ABE0..1AC00. The first interval contains twelve original NOP words and an EBREAK word; the final32 source bytes are FF. These observations do not authorize silently filling them. The file-backed flash bounding end is1ABE0,32 bytes shorter than the original payload endpoint. `report.json` gives every gap's source offset/SHA, zero/FF counts, actual witness coverage/padding hash/value counts, mismatch counts and hypothetical constant-fill differences. No flat image was assembled even in a temporary file.

Consequently neither concatenating section data nor treating PT_LOAD padding as original data is safe. A section-concatenation export would place the vector/header data at offset4 instead of offset38. A real objcopy invocation may produce a byte file; that fact would not close these layout, content or dependency gaps. Objcopy was not invoked here, and its actual selection/LMA/padding behavior remains an explicit release check.

## Reset, vector and initializer obligations

Source bits give the ID2966 flow `8000 JAL→186AA` reset, not a direct first jump to40000. Reset forms GP20004000 and SP20010000, copies128 bytes from flash1AB60 to `[20004000,20004080)`, zeros RAM through2000C958, writes MTVEC803B and MEPC9008, and at18730 jumps to40000. Header offset38 contains8000; offset40 contains18738, whose original instruction is MRET. The captured header/vector region is `[8038,8180)`. Vendor vector-mode and resident handoff ABI are not established merely by these observed CSR values.

The initializer is a real RO source at VMA=LMA1AB60. The RAM allocation is separate NOBITS `[20004000,2000C958)`: PT_LOAD file size0, memory size35160. It must not be appended to the flash payload or used to extend its end to a RAM address. Initialized RAM comes from executing the original copy loop, rather than initialized bytes in the RAM PT_LOAD.

The copied initializer's offsets12/28/36 contain pointers1AB38/1AB42/1AB44. All three point into an unrepresented native interval; the witness's loader bytes there are zero. For example the source U16 at1AB44 isFFF1 but the witness's LOAD value is0000. Thus retaining the initializer itself does not preserve the data reachable from its pointers.

Retained source payloads also have different startup layouts. The API BOOT is12288 bytes at modelbase1000, first jump2BD8, initializer3E90 of104 bytes and MEPC1A52. The other retained API runtime has initializer1A7E0 of136 bytes and MEPC8FE6. ID2966 instead uses128 bytes and MEPC9008. All have a final handoff to40000 outside their payload ranges. These are independently hash-bound original files, not proof that a particular BOOT/runtime pair is installed or compatible.

## Before supplying a formatter

The release contract must prove intended slot/base and physical load aliases; correct entry/header/vector/reset/copy layout; every intended flash byte or a reviewed treatment of each gap; actual resident/version/function-slot and callback-context compatibility; and separation of decoded payload, server encoding and OTA framing. Length, page alignment, permitted padding, checksums and the actual BOOT/runtime target/version pairing must be tested at their own formatter boundary. A numeric witness, original byte coverage, or successful host model does not establish those hardware/OTA outcomes.

Read-only byte-exact replay in the original workspace snapshot:

```powershell
python -B apk-analysis/tsl9-ota-image-contract-2026-10-21/native-image-review/check-image.py --check
```

The checker reads actual ELF/program headers, immutable receipts and original runtime/BOOT/startup bytes. It invokes no producer, compiler, linker, disassembler, objcopy, target or network. It writes nothing in `--check`, and no ROOT/native/D file or older seal was modified.
