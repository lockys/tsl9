# Real ET_REL addrsig adapter observation

Status: **INCOMPLETE_FAIL_CLOSED**. This is an object-local parser/adapter integration observation, not a cross-object comparison.

Run from the repository root with `python -B experiments/v4160-105c4-real-addrsig-next/run.py` and `python -B -O experiments/v4160-105c4-real-addrsig-next/run.py`. Output is JSON on stdout; preserve existing receipts rather than redirecting over them. Each run uses a uniquely created temporary directory and attempts cleanup on context exit; its location follows host temp configuration and is not verified to be outside the repository. The source, manifest, reference BIN and two host tool hashes are checked before and after; exact ordered commands, paths, hashes and results are in `normal.json` and `optimized.json`. Commands use argv arrays without a shell. The parser and adapter are the existing modules, imported without bytecode writes.

The saved receipts predate harness hardening and remain historical: they do not record implementation hashes or Python version. The current driver hashes parser and adapter bytes before executing those exact bytes, rechecks paths after loading and at the end, and records driver/parser/adapter hashes and Python version. This does not authenticate the implementation, dependencies, Python interpreter or initially executing driver, nor exclude transient changes. Real-object positive checks remain count-based; separate synthetic tests independently specify ordered complete identities including repeated references.

Run the synthetic controls with `python -B experiments/v4160-105c4-real-addrsig-next/test_review.py` and `python -OB experiments/v4160-105c4-real-addrsig-next/test_review.py`. The same commands also work with Python's `-I` isolated mode. Five tests passed in each of the four normal/optimized and isolated/non-isolated combinations. They cover malformed ELF bytes, coherent malformed adapter dictionaries with exact rejection reasons, inconsistent dictionaries, and a simulated missing-implementation startup error producing JSON and exit 1. Startup hash mismatch, syntax and import-time exceptions were not individually tested; they enter the same guarded initialization. Failures before the guarded entry point (including Python startup, standard-library imports, and driver compilation), output errors, and `BaseException` subclasses are not covered by the JSON contract. These are synthetic controls, not real-object evidence.

## Review follow-up and receipt preservation

The historical receipts contain counts and hashes but not ordered symbol identities or the object bytes. No independently derived oracle for actual object identities is available from these receipts, and no compiler harness was run in this follow-up; the real-object mapping and ordering gap therefore remains. A future independent observation must retain object bytes and derive symbol-level expectations separately before testing the adapter; synthetic identities are not a substitute.

SHA-256 measured immediately before and after this follow-up (the files are untracked; this local inventory is not an independently versioned or authenticated baseline):

| Receipt | Before | After |
|---|---|---|
| `normal.json` | `24b8eaeab9f46b04c0c05a00b3a96d64bda82958a375c739029885e042fe8929` | `24b8eaeab9f46b04c0c05a00b3a96d64bda82958a375c739029885e042fe8929` |
| `optimized.json` | `6bb516df4829a4d580280e7e7f89574c44f1b12ab113d7e1b3405e2ea2d66d8a` | `6bb516df4829a4d580280e7e7f89574c44f1b12ab113d7e1b3405e2ea2d66d8a` |

## Actual results

Both runs completed successfully for both manifest C and C++ profiles. Actual original, split, and leaf ET_REL bytes were inspected, target-checked, and passed directly to the adapter. The table is identical for both profiles and both Python modes:

| Object | SHA-256 | addrsig link / symtab | identities or entries |
|---|---|---:|---:|
| original | a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a | 205 / 205 | 112 identities |
| split | addb7dafac79cfcca8038e5b58c261e4ff0657d49d4050f8e0466c140fff4656 | 204 / 204 | 111 identities |
| leaf | 4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c | 8 / 8 | 1 identity |
| `ld.lld -r` combined | 80f97123fe3114833a37f59005207a1e5f9c1b50efb53dec5d6437d876273204 | 0 / 204 | 112 entries; rejected `addrsig link` |

Negative controls derived from actual original parser output rejected zero links, a wrong link, a missing link, and duplicate referenced symbol metadata in normal and optimized modes. These mutated dictionaries are adapter controls, not authentic parsed objects. No enforcement relies on Python `assert`. The combined object's expected rejection means **incomplete**, not a successful equivalence comparison; no numeric candidate fallback is used.

Temporary sources and objects may remain after abrupt termination or cleanup failure; directory permissions depend on the host and do not guarantee privacy. Receipts and command output contain usernames and local paths; protect them and review/redact paths before sharing (redaction changes the receipt). Do not overwrite historical receipts.

Compiler resource headers, include closure, host tool dependencies and their provenance remain unknown/unpinned; input and executable hash checks do not establish them or exclude transient changes. Object-scoped identities do not establish cross-object equivalence, ABI, linker remapping, firmware equivalence or runtime behavior. No installation, final target execution, emulation, or flashing was performed.
