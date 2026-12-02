# 105c4 split metadata diagnostic

This is an **offline diagnostic**, not a replacement for the strict checker. It always exits 1 and reports `passed: false`: the strict mismatch remains. It does not establish equivalence, firmware correctness, flashability, or device behavior. In particular, **aggregate addrsig entry identity remains unresolved**.

## Reproduction

The baseline below is the freshly compiled object set from the requested local experiment. Its provenance and compiler environment are trusted, not independently established by this diagnostic. The aggregate infrastructure freshly compiles the split and leaf, relinks all 140 baseline inputs and checks that relink byte-for-byte against the saved aggregate. It then links the 141-input candidate and repeats after the 72 aliases. Existing source, BIN, checker, and baseline files are not modified; generated files use the system temporary directory outside the repository. The script rejects a temporary directory inside the repository.

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
$baseline = 'C:\Users\locky\AppData\Local\Temp\v4160-fresh-source-tx-d6847dou\baseline'
& $py -B experiments/v4160-symbolic-direct-full-next/split_metadata_diagnostic.py --baseline $baseline
& $py -O -B experiments/v4160-symbolic-direct-full-next/split_metadata_diagnostic.py --baseline $baseline
```

Both runs observed `STRICT_MISMATCH_FAIL_CLOSED` and exit 1. Missing inputs, changed expected observations, malformed data, and rejected-control failures instead yield `INCOMPLETE_FAIL_CLOSED`, also exit 1. No Python `assert` is used for guards. The JSON includes each input's actual decoded entries and identity multiset, mapping rows, both aggregate stages, and mutation results separately for C and C++.

## Observations in both C and C++

The existing strict symbol projection retains multiplicity and only normalizes numbered local mapping labels and the two target section names; it does not discard `.comment` or ABS. Both before and after aliasing, baseline-only is empty and candidate-only is exactly one each:

```text
('$d', '.comment',       0, 0, 0, 0)
('$d', '<SPECIAL:fff1>', 0, 0, 0, 0)
```

The input `.comment` mapping rows are owner ordinal 130 `$d.112`, split ordinal 129 `$d.111`, leaf ordinal 3 `$d.1`, all zero-valued local symbols. This is consistent with the extra compiled leaf contributing a `.comment` mapping row; it does not prove per-symbol linker provenance. Input inspection did not reveal corresponding ABS rows; the aggregate ABS addition is observed, not attributed. The diagnostic outputs the original names, indices and all fields for these mapping rows, including aggregate rows. It neither filters the two rows nor changes the original comparison.

The original owner, split and leaf addrsig streams are linked to their input symbol tables and decode to 112, 111 and 1 entries, with 224, 222 and 1 bytes. The target appears once in the owner as ordinal 145 (`91 01`), absent in split, and once in the leaf as ordinal 5 (`05`). The complete decoded input identity multisets match after *only* canonicalizing the stock target section and `.leaf`; multiplicity and name, value, size, info and other are retained. The raw owner bytes do not equal split plus leaf bytes. This input observation explains the differing encoding length, not aggregate semantics.

For each language and stage, the aggregate addrsig is nonempty and has `sh_link=0`: baseline 10,595 bytes, candidate 10,594 bytes. Consequently no aggregate entry is claimed to resolve to a symbol; a byte concatenation or a modified header would not establish its identities. The aggregate also contains unrelated empty unlinked input sections, so input-level observations are not a complete aggregate identity proof.

Real ELF negative controls mutate the candidate mapping symbol value at each stage and the leaf addrsig ordinal, ULEB terminator, and section-header link. Missing and duplicate entry controls alter the decoded multiset in memory. All were rejected in both profiles and both Python modes. These controls are diagnostic checks, not evidence that every possible corruption is detected.

The strict failures remain the two symbol-projection comparisons and raw input-stream equality in each language; see `fresh_aggregate_tx_probe_v2.py` for the original full set of comparisons. Original researcher evidence: `C:\Users\locky\AppData\Local\Temp\acp-delegate\del_mwkg5yi8_g1rl.out`. Neither this report nor the diagnostic changes that checker's policy.
