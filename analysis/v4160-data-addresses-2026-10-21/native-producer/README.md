# Retained original RO fragments: native data component

This component emits21 private GLOBAL OBJECT byte arrays,285 bytes in total. It adds no code, RAM, canonical labels, undefined symbols or relocations. All sections are PROGBITS, flagsALLOC/read-only, alignment1. The header declares external C linkage when compiled as C++, retaining byte-identical C11/C++17 object files.

The current660-allocation baseline leaves17 available source gaps,261 bytes, inside the separately reviewed potential-read source interval. The74-byte gap `1A636..1A680` is split into50 bytes followed by the two12-byte record views at `1A668` and `1A674`. Adding the two lower12-byte views at `19DE0` and `19DFC` yields21 nonoverlapping sections and285 original bytes. No existing storage is emitted again, no source-exterior tail is synthesized and no missing-domain assumption is supplied.

The four records preserve exactly eight nonzero source pointer words and four null words. Their words remain fixed original-VA numeric values; there are no R_RISCV_32 records and arbitrary rebasing is unsupported. The parent integration separately verifies the eight real code targets and may bind the existing address-only canonical names to true RO sections. This source defines only its21 private byte-array objects. Those object sizes describe the reconstructed views, not original C whole-object extents or an actual resident's maximum read domain.

`sections.json` gives every original interval, byte string, hash and symbol. `sections-origin.json` pins the baseline and exact text of the parent helper's three pure interval functions. The generator evaluates only those selected host functions; it does not invoke the parent verifier's imports or main. `plan.json` additionally requires three completed, byte-checked independent admission seals: record-views, retained-read-domains and data-obligations. Source/proof drift fails read-only replay.

The canonical standalone receipt is `build/d19c69bc51e6451ca4f098e87ffa30a3/verification.json`. Both actual LLVM18 RV32 ET_REL objects contain exactly21 allocated RO sections,285 source bytes,21 OBJECT definitions,0 UND and0 relocation records, and are byte-identical. Fifteen actual ELF mutants per language are rejected by the same inspector: ABS substitution, type/size/value/binding/visibility changes, writable or misaligned data, changed bytes/pointer/null, extra global or UND, and an actual added R32 record. Compilation and static inspection do not execute the target. The preceding `75f8280e9b0d4a459aca09345fa86f05` receipt is the successful preflight before the third proof's exact terminal filename/hash was available; the canonical receipt follows that final proof pinning and yields the same data-object hash.

An earlier audit completed the compilation/negative inspection but failed while serializing the external compiler path into receipt metadata. That earlier build directory is retained as history. The corrected path handling was followed by the fresh successful canonical audit above; the earlier attempt is not used as a PASS receipt.

Replay from the workspace root:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-data-addresses-2026-10-21/native-producer/generate-native.py --check
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-data-addresses-2026-10-21/native-producer/audit-native.py --check apk-analysis/tsl9-v4160-data-addresses-2026-10-21/native-producer/build/d19c69bc51e6451ca4f098e87ffa30a3/verification.json
```

Both commands are read-only. The final seal lists every retained producer file except itself, including the canonical receipt and actual objects/negative fixtures. A full baseline link is not performed by this producer. Runtime pointer lifetimes, arbitrary aliases, finite-index invariants, original resident identity/ABI, physical memory access and OTA acceptance remain unproved. No ROOT/D/frozen source or earlier seal is modified; no network, target execution, emulation, hardware action or BIN generation occurs.
