# 0x10408: pinned original sections in the selected link

`diagnostic_compact_fresh.py` now enforces original-BIN bytes and placement for
both the actual selected-link caller `.text.tsl9_events_139a6` at `0x139a6`
(8 bytes) and leaf `.text.tsl9_state_leaf_entry_10408` at `0x10408` (6 bytes).
The original BIN is SHA-256 pinned by the diagnostic. Separately, a byte of
each real linked ELF section is changed in a temporary copy and the narrow
original-byte guard must reject it with the correct section-specific error.
The existing JAL target and baseline checks also remain in place.

`audit_saved.py` additionally checks the leaf RELA section's exact flags
`0x40`, address `0`, and alignment `4`, beyond its name, type, destination,
size and symbol table link. `test_real_object_mutations.py` modifies each of
these three ELF32 section-header fields in temporary copies of both language
and both link-stage objects, requiring the check to reject them.

Both normal and `-O` runs observed C/C++ selected links of 6,266 sections and
73,672 bytes; the two section checks and mutations passed. The *whole selected
set* still differs from the original by **93 bytes** in each language. The
experiment intentionally exits 1 with `passed: false`: matching these two
sections and seven-leaf baseline does not prove the original-image comparison,
full compiler provenance, formal-source integration, runtime ABI, or hardware
behavior. The other experiments, saved objects, ELF parser, toolchain and
reference are local dependencies, not all authenticated or included here.

```
python -B experiments/v4160-10408-aggregate-audit/test_real_object_mutations.py
python -O -B experiments/v4160-10408-aggregate-audit/test_real_object_mutations.py
python -B experiments/v4160-10408-aggregate-audit/test_audit_saved.py
python -O -B experiments/v4160-10408-aggregate-audit/test_audit_saved.py
python -B experiments/v4160-10408-aggregate-audit/diagnostic_compact_fresh.py --linker C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe
python -O -B experiments/v4160-10408-aggregate-audit/diagnostic_compact_fresh.py --linker C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe
```
