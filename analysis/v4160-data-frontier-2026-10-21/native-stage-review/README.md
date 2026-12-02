# Independent finite-data native-stage review

PASS for actual receipt `finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json`, SHA-256 `19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45`. This review parses the real C/C++ objects and numeric witnesses with a separately sealed ELF32 reader. It does not run a producer, compiler, linker, target or emulator.

The actual new module has ten real ALLOC-only PROGBITS RO sections, alignment1, totalling232 original bytes: seven canonical data objects (58B) and three private U16 source carriers (174B). C/header declarations and all87 U16 values were independently parsed and compared byte-for-byte with fixed original ID2966 source. The unit has no undefined symbols or relocations and exports exactly the ten intended OBJECTs.

The seven closed names are19DEC,1A69C and the five conditional literal identities1A608/614/61C/628/62C. Each is uniquely a real section-relative GLOBAL OBJECT of the exact admitted size and default visibility. The three original parameter names1A430/454/478 remain GLOBAL NOTYPE0, size0, value0, genuine UND in the partial object, even though privately named carriers now hold their observed source bytes. They acquire no alias or automatic binding. Their three2B gaps remain unallocated. Numeric witnesses assign unresolved names numbers only; those assignments are not implementations.

Every old641 nonempty allocation preserves data, type, flags, size and alignment; every inherited numeric-witness section retains its address and original bytes. All old symbol occurrences except the seven intentionally converted canonical records are preserved, including local/SECTION symbols, size/value, binding/type and raw `st_other`. Other global/weak/UND identities remain unchanged. The entire8107 semantic relocation Counter, including same-site multiplicity and addends, is identical. Every other relocation's exact symbol role is also preserved; all own-HI LOW targets remain backed by the actual owning HI section.

The source preflight found a real verifier issue: its original extras allowlist would reject normal compiler mapping records. `preflight.json` preserves that finding and the then-current source pins. The producer retained the failed run and corrected the gate before the accepted receipt. The corrected and independently verified rule compares the actual compiled-unit metadata Counter, excluding its null symbol and seven closed names, plus ten output SECTION records. Its only linker normalization is narrowly checked: local info0/value0/size0/other0 metadata in nonallocated SHT_RISCV_ATTRIBUTES becomes SHN_ABS0. That local mapping record is not a global provider. All26 actual added metadata occurrences match this exact Counter; no `$d` name allowlist or broad ABS exception is used.

Final actual counts are651 allocations,70764 code bytes,3962 RO bytes,842 allocated globals and4516 allocated locals. Allocated-symbol counts include symbols of empty allocated sections and are distinct from physical allocation counts. UND is exactly old30 minus the seven names, leaving23. The strict-link log names exactly those23 and no strict ELF exists. Both languages produce object SHA `25c605fdaa870e985da07dc290ed73dae1caed57e2e7609f2ce9129094701872` and numeric-witness SHA `4d0e8f487d47a2a84c6e28f76ad540d1cf06dc573faf79f8818716a42265fe57`.

All source pins and four bounded role-proof seals/members are reread and verified. Each of the ten actual ELF countercases per language is independently rejected and its bytes checked to be precisely the claimed mutation (ABS, FUNC, size, offset, flags, section, visibility, payload, NUL or U16 content). No additional mutation or target test was introduced.

Read-only byte-exact replay from the workspace root:

```powershell
python -B apk-analysis/tsl9-v4160-data-frontier-2026-10-21/native-stage-review/check-stage.py --check
```

The absolute path also works from another working directory. Replay reads immutable source/proof/receipt/artifact inputs, rederives the exact review bytes and verifies sealed members. No mutable ROOT README is used as a historical input. The new array extents describe reconstructed storage; original C extents, opaque resident ABIs, parameter state/alias/lifetime closure, hardware, native BIN and OTA remain unproved. No ROOT/native/D file was modified by this reviewer.
