# B0B0 record unit split — offline ET_REL experiment

This is a **compile-only** replay. It removes the one complete `REGION void tsl9_record_dispatch_provider_b0b0(void)` byte string from an independent temporary copy of the curated unit. The adjacent comment and all other source bytes are retained. No candidate is added, and no existing source or integration is changed.

## Identity and provenance

The verifier requires exactly one `record-helpers` unit and matching destination entry in `src/source-manifest.json`, including profile `queue-consumer-a0-a5`, origin path, empty replacements, and SHA-256 `deebd11bf4d9f852eade96fb581004ae2edbbbc14e3fbd11c5811bcd64e9e2f6` for both `src/native/receive/record_helpers.c` and `experiments/tsl9-record-helpers/src/record_helpers.v1.c`. Their bytes must also match. The same pin appears in `experiments/tsl9-record-helpers/spec-v1.json` and `source-extension-v1.json`.

At preparation time the Git worktree was dirty: the source and origin were **untracked**, and the manifest was modified. The matching hashes identify the present bytes, not a trusted official release. A separate GitHub tree lookup at `a17bbe64cd81345f04ce6183069be2aa88535dfc` found matching Git blob IDs for both source files, the manifest, the flags script and ELF reader; this does not establish the integrity of the broader publication. No dirty files were reset. Each future run rechecks the pinned entries and bytes, irrespective of Git status.

The exact bytes of `scripts/verify-curated-source.py` (SHA-256 `1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832`) and the existing ELF reader (SHA-256 `00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141`) are checked before executing those same in-memory bytes; the former supplies its actual `flags(unit, mode)`. The order and owner-boundary helpers are now external: `experiments/v4160-b0b0-rela-order-guard/guard.py` is pinned at SHA-256 `b21ed6d1909b2cd5b51642fdf3449f5b9ae59a20891ac1f8c28f08eb080045d8`. Every `facts` call reads and hashes it, directly executes those same bytes, and calls both helpers; a missing or mismatched file fails closed. This additional dependency is part of the trust boundary. No unverified intermediary experiment is imported. The compiler is an explicitly supplied absolute path and must hash to `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` before and around every invocation.

## Synthetic tests (do not compile C)

From this directory:

```text
python -B test_verify.py
python -B -O test_verify.py
```

These require both the **pinned ELF parser and pinned RELA guard** at the paths and hashes above, even without compilation; a missing or mismatched dependency fails the tests. They use synthetic objects and in-memory, bounded ELF32 RISC-V ET_REL bytes, not compiler output. The manifest test temporarily mocks only `SOURCE_SHA` to the actual synthetic-source hash: a passing manifest precedes individually checked schema, path, hash, profile, missing and duplicate mutations, with exact expected errors. This prevents source-hash failure from masking field checks. An origin/curated byte mismatch with both SHA-256 checks passing would require a collision and is not claimed as tested.

Order tests exercise same-site and cross-site order, interleaved sites, duplicates, empty relocations, symbol metadata and owner/boundary guards. The parsed ELF fixture has two actual SHT_RELA sections, one per owner; both owner indices are valid and unique. Its 12-byte `.text.keep` contains `jal ra, 0` followed by `auipc ra, 0; jalr ra, ra, 0`, so the type 18 `R_RISCV_CALL` at offset 4 fits through offset 12. The test checks the section bytes and each fixture relocation's width against its owner, parses both original and split fixtures, and verifies a positive comparison. It then swaps either two 12-byte records inside `.rela.keep` or the two 40-byte RELA section headers, reparses the mutated bytes with the pinned parser and invokes the real `compare`/`facts` and guard. The latter header swap changes parser section order without changing owner indices. For this fixture the observed decoded records `(owner, offset, type, addend)` and comparison results were:

```text
baseline:    [('.text.keep', 0, 17, 0), ('.text.keep', 4, 18, 1), ('.other', 0, 20, 2)] -> pass
same owner:  [('.text.keep', 4, 18, 1), ('.text.keep', 0, 17, 0), ('.other', 0, 20, 2)] -> rejected
cross owner: [('.other', 0, 20, 2), ('.text.keep', 0, 17, 0), ('.text.keep', 4, 18, 1)] -> rejected
```

Both mutations raise exactly `retained functions, allocated sections, RELA or raw symbols differ`. The tests also check that all non-RELA comparison facts remain equal and that the RELA facts are precisely the expected permutation, so the compare rejection is due to order. In the 592-byte split fixture the record swap starts at byte 236; the header swap exchanges bytes 512–551 with 552–591. The fixture tests this parser/guard path, not full ELF validity, linker semantics or all possible ELF files. Guard checks use explicit exceptions, not Python `assert` statements.

## Recorded offline replay

The synthetic suite passed **26 tests** in both normal and `-O` modes after the fixture correction. A compile-only split replay with the local dependencies and pinned Windows Clang was also rerun and passed in both modes, building C11 and C++17 original/split temporary objects each time:

```text
c: retained facts match; removed-section RELA: []
cpp: retained facts match; removed-section RELA: []
ET_REL facts only; no link, execution, loader simulation, ABI or integration equivalence
```

These are local results; no Git or remote availability check was performed. In particular, they are not a claim that the pinned parser, guard, experiments or other dependencies have been committed remotely or that clean main can replay them.

Before the restricted mapping-symbol normalization was added, the same comparison failed closed: diagnostic inspection of the C pair found retained function bytes, allocated sections, relocations, relocation symbol facts and globals equal, but assembler mapping labels had renumbered. The current check normalizes only unreferenced mapping-label suffixes under the restrictions below; it does not ignore their location, kind or multiplicity. The temporary objects were discarded; this record does not provide independent ELF artifacts.

## Replay, only when compilation is permitted

```text
python -B verify.py --clang "C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe"
python -B -O verify.py --clang "C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe"
```

The indexed path is an example; the absolute CLI path and hash are checked on each run. It compiles original and split temporary copies under the manifest profile for each of C11 and C++17 (four `-c` jobs), each with a 120-second timeout. Output is confined to a system temporary directory, which is removed on exit; no receipts are retained. Clang is not a target executable; the `.o` files are read as data only. No link, target execution, ELF loader or ISA simulation, or network operation is requested by this script.

## Comparison and limits

For each language the verifier requires unique source-region names, exact matching strong, visible function symbols and raw function bytes for every retained region, and an isolated original target section. It compares the names, types, flags, alignment, size and bytes (or NOBITS size) of **all SHF_ALLOC sections** except the removed `.text.tsl9_record_dispatch_provider_b0b0`. Every relocation outside that section is compared as the exact RELA `(owner, offset, type, addend, raw symbol name)` tuple paired with its referenced symbol's section-name or special-index owner, value, size, info and other. Before comparing records, every relocation section, including empty sections and sections for the removed target, must have a valid nonzero owner section index; at most one relocation section may reference each owner index, regardless of section name. The pinned parser accepts only SHT_RELA (type 4), rejecting SHT_REL (type 9); the facts guard also rejects type 9. This fail-closed restriction prevents its flattened list from hiding composition boundaries between sections with the same owner. An otherwise valid empty relocation section need not exist on both sides. No retained RELA records are sorted: the complete sequence in parser appearance order must match, including order across different owners and offsets and all duplicates. This conservatively preserves adjacency as well as per-site order; even a harmless cross-site reorder fails. An incoming relocation to the removed symbol or its section is rejected. Every non-null section must have a nonempty, unique name, including nonallocated sections and relocation owners and targets. Only retained local NOTYPE, size-zero mapping symbols whose entire names match `$x.[0-9]+` or `$d.[0-9]+` are normalized: the numeric suffix is discarded, but kind, valid section owner, value, info and visibility/other are compared as a tagged multiset, preserving duplicates. The section must be nonempty and the section-relative value must be between zero and its size inclusive (an end marker is permitted). A relocation referencing any such mapping symbol, including from the removed section, fails closed. All other named retained local symbols and remaining global symbols are compared without renaming; their raw differences fail closed. In the removed section only the designated function and local NOTYPE or SECTION symbols may be excluded; extra global, weak, or object definitions and global/weak aliases are rejected. Local NOTYPE labels and aliases are not distinguished. Removed-section RELA entries are excluded from the retained comparison and reported separately in parser order. C and C++ source-region symbol inventories must agree. The stricter ordering can reject a linker or compiler reordering that might otherwise be harmless; such a failure is not evidence of equivalence. Nonallocated section payloads and ELF bookkeeping/file/section symbols are outside the section-byte comparison; relocations outside the removed section are still compared. The policy may reject legitimate changes to dependencies used only by the removed function rather than guessing a normalization.

Passing establishes only these selected object facts for these four builds; it does **not** establish linkability, placement, execution, ordinary C ABI, behavior, firmware readiness or whole-integration equivalence. Hash pins establish identity, not compiler or parser trustworthiness. Hash-before/after does not eliminate TOCTOU; compiler resources, system libraries, configuration and the `stdint.h` header closure are not pinned or sandboxed. A trusted environment is a prerequisite: temporary paths and the reduced environment are not a sandbox or security boundary. A different header/tool environment can change results; mismatches must fail, not be interpreted as success.
