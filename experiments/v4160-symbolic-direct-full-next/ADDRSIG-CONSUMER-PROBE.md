# Synthetic addrsig consumer probe

This independent, offline experiment tests the configured LLVM LLD consumer, not the firmware or the strict split checker. It does **not** resolve the identity of the diagnostic's unlinked aggregate entries, establish aggregate equivalence, or justify relaxing any check.

## Reproduce

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -B experiments/v4160-symbolic-direct-full-next/addrsig_consumer_probe.py
& $py -O -B experiments/v4160-symbolic-direct-full-next/addrsig_consumer_probe.py
```

The script embeds its entire assembly fixture, uses no baseline files or project helpers, and creates and removes source, objects and outputs in a system temporary directory outside the repository. It rejects a temp root inside the repository. `ADDRSIG_CLANG` and `ADDRSIG_LLD` optionally override the configured NDK paths. JSON records commands, return codes, stdout/stderr, symbol values, section metadata, and SHA-256 hashes; errors yield `INCOMPLETE` and exit 1. Guards do not use Python assertions. The all/none controls must pass, and every safe link must succeed; safe outcomes are reported rather than assumed.

## Observed on this host

Both normal and optimized runs completed with identical outcomes. Android NDK clang 18.0.2 SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`; LLD 18.0.2 SHA-256 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`. Source SHA-256 `270a03b7b013163666370cc513b5d071d2cfab141972f1da69041de4b525189c`; compiled ET_REL SHA-256 `78160240785dfd8f2b19191fef31d972a7c6d1b11b9b6a48d92a18e49e57296e`.

The ELF32 RISC-V object has identical two-byte `ret` functions `a` and `b` in distinct executable sections. Its addrsig section links to symtab 7 and contains `04` (ordinal 4, `a`); `b` is ordinal 5. The missing-entry variant sets section size to zero; the additional-entry variant appends `04 05` and redirects the section offset and size to that payload. Other variants replace the single entry. Unlinked variants additionally set `sh_link` to zero. The probe checks all changed byte offsets against the permitted fields, and checks each linked/unlinked pair differs only in `sh_link` (offset 548 in this run). For unlinked variants no symbol identity is inferred.

| input entry | sh_link | safe | all | none |
|---|---:|---|---|---|
| 04 (`a`) | 7 | separate | folded | separate |
| 05 (`b`) | 7 | separate | folded | separate |
| empty | 7 | folded | folded | separate |
| 04 05 (`a`, `b`) | 7 | separate | folded | separate |
| 04 | 0 | separate | folded | separate |
| 05 | 0 | separate | folded | separate |
| empty | 0 | separate | folded | separate |
| 04 05 | 0 | separate | folded | separate |

All 24 links succeeded. Folded means the two output ET_EXEC symbol values match; separate means they differ. Here separate values were 69844 and 69846; folded values were both 69844. For all four unlinked safe cases LLD warned: `ld.lld: warning: <temporary input path>: --icf=safe conservatively ignores SHT_LLVM_ADDRSIG [index 6] with sh_link=0 (likely created using objcopy or ld -r)`. The path varies per run; the JSON contains the exact complete diagnostic. No warning appeared in all/none. Removing the linked entry allows safe folding, unlike marking either function; adding the second entry retains separation. Changing unlinked bytes or size did not change the observed safe result, consistent with the warning, but is not proof about all possible inputs or linker versions. The all and none controls establish that the identical functions are respectively foldable and independently retained in this fixture. Output hashes for the two observed layouts were `70847618e70d3c543a373dbb81bb1d04a0e23709c9ba609daba40c47c71b6294` (folded) and `0cb627c4de7a10980a0e15b2f870a9f7ce4dbfc49b3630515f2928fb1e193188` (separate).
