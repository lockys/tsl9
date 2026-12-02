# In-memory patch check (turn 54)

Run using the indexed Python only:

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B experiments/v4160-tool-index-inmemory-check-turn54/check.py
```

Run the isolated regression tests with the same interpreter and `-B`, substituting `test_check.py` for `check.py`. They use in-memory inputs and simulated post-check drift and errors.

The checker reads only the fixed proposal and two installed scripts; it never invokes them, git, a compiler, or any other tool, and writes neither scratch files nor projected outputs. It snapshots and hashes all three inputs before and again after even on a check failure. It reports a projected SHA-256 only when the whole patch passes. The before/after comparison detects observed changes, not all possible concurrent changes or TOCTOU races.

The supported subset consists solely of paired `--- a/` / `+++ b/` headers for exactly the two known paths, and LF-terminated unified hunks with exact numbered positions, counts and byte context. No fuzz, offsets, file creation/deletion, renames, no-newline markers, metadata, or line-ending/BOM normalization are supported. CRLF bytes and UTF-8 BOM are retained and compared literally. Inputs are capped at 1 MiB and 20,000 lines each, and 200 hunks total. The checker stops at the first patch error, so later hunks are not validated after failure. Any false result exits 1.

## Observed result

Eleven synthetic success/rejection checks passed, including header-like deleted and added content, duplicate and missing lines, duplicate/missing/unknown paths, exact mismatch, BOM and CRLF. The actual patch returned `local_apply: false`, `passed: false`, exit 1: exact context mismatch in `skills/scripts/lib/ToolDiscovery.ps1` at original line 200. The patch uses LF, while both installed scripts use CRLF and have UTF-8 BOMs. There was no normalization and no projected hash because the complete patch did not apply. The patch was not changed.

Before and after SHA-256 values matched for all inputs:

- `proposal.patch`: `06f303f474807174f88a472a11c898ef4689ca7fd02ce61fff79aa8ee1e02d99`
- `skills/scripts/lib/ToolDiscovery.ps1`: `90b23fd17680349f6d14053835b6936bbb81e32b103725953e8ceb4654324eda`
- `skills/scripts/refresh-tool-index.ps1`: `2439a5f12a5bfc1d7daf24e3371bd46773c70518d97359377ef0796379c1d236`

This is a byte-level applicability check, not a PowerShell syntax or behavioral assessment; no target, hardware, compiler, ISA, or global index was executed or modified.
