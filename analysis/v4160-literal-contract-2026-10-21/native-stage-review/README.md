# Independent version-literal native-stage review

PASS for the actual C/C++ artifacts in `version-literal-extension-e18f9d93ea074c468930b7192aeeb65d`. Receipt SHA-256: `c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf`. The reviewer ran a separate bounded ELF32/section/SYMTAB/RELA parser; it did not run the producer, compiler, linker, target code or emulator.

The new module supplies exactly the original 22 bytes `[0x1AB1C,0x1AB32)`, `CH32V20x_BLE_LIB_V1.3` plus NUL. The canonical name is uniquely a default-visibility GLOBAL STT_OBJECT of size22, offset0 in its own real ALLOC-only PROGBITS section, alignment1. It is not ABS, a section alias, a function, or reused neighboring storage. The two-byte gap `[0x1AB32,0x1AB34)` remains unallocated. The unit itself has no relocations or undefined symbols.

The independent original-role proof is hash-bound at `../independent-literal/review.json` (`e396fd95376f501547fc015cb7a39b9d26ae6e029f6053a73aab49aab913a0d7`), together with every member of its completed seal. This review supplies storage/identity for the observed prefix plus NUL. It does not infer an original C declaration, larger object extent, or an opaque resident routine's maximum read length.

Actual checks in each language:

- The complete fresh baseline artifact has 640 nonempty allocations, 8107 RELA and 31 named true UND. Its object/witness hashes match the previously reviewed fixed bytes.
- Every old allocation preserves its data, type, flags, size and alignment. The result has 641 nonempty allocations, 70764 code bytes and 3730 RO bytes. Only the 22-byte RO section is new.
- All old symbol occurrences are retained, including local symbols and SECTION records, binding, type, size, section/value and raw `st_other`. All noncanonical global/weak/UND records remain identical. Allocated globals rise from831 to832; allocated locals from4494 to4496. These symbol counts use the allocated-section flag, including symbols of empty allocated sections; they are not physical-storage counts.
- All 8107 semantic RELA occurrences are preserved with `Counter`, including same-site multiplicity and addends. Every other relocation's actual symbol-role identity is also preserved. There are 1076 PCREL HI sites and1074 LOW sites: each LOW points to an actual HI at its real owning section. The two extra HI sites are retained; no rule incorrectly requires every HI to have a LOW.
- The sole canonical reference remains the original type23/addend0 HI at PC199FC. Its target is now the true literal object. No new reference or executable instruction was manufactured.
- Every captured numeric-witness byte equals the fixed original ID2966 source at its admitted placement, and every inherited numeric-witness section is unchanged. This witness is an address/byte inspection artifact, not firmware.
- The remaining named UND set is exactly the old set minus this canonical name (31→30), with all other types and symbol roles preserved. The actual strict-link log names exactly these30 failures and no strict ELF exists.
- All ten actual countercase files per language were reread, hash-checked and independently rejected. Their bytes also match precisely the claimed mutations: ABS at the same number, FUNC type, size21, offset1, local binding, changed content, missing NUL, writable allocation, wrong section and hidden visibility. The tests do not merely trust their recorded `rejected` flags.
- C and C++ integrated objects have the same SHA-256 `2683ebb66dfa5f0107dbaca35495cdf629ca645698f223cc7f266554bce16aac`; numeric witnesses share `832f94f842c05170d764babd37046d7c1c836fffa091849e15f7c2f437f542ce`.

All42 producer/baseline source pins are checked. The producer's `defined()` predicate itself omits local symbols and `st_other`; this independent review adds the complete actual-symbol checks described above. No artifact blocker was found. This is a statement about these pinned outputs, not a claim that an unchecked future producer run preserves every property automatically.

Read-only byte-exact replay from the workspace root:

```powershell
python -B apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py --check
```

An absolute script path also works from another working directory. Replay uses immutable receipt/artifact/source/proof paths, rederives the report, and verifies its exact bytes and sealed members without writing. No mutable ROOT README is used as a historical input. Resident identity, original ABI, platform implementations, hardware behavior, final native BIN and OTA remain unproved.
