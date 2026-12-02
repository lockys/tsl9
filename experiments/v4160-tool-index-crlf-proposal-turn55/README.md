# CRLF proposal, turn 55

`proposal.patch` is independent of turn 52 at check time. Its 155 hunk-body records use CRLF; its 16 file/hunk header records use LF. Replacing CRLF with LF in this patch reproduces the turn 52 patch byte-for-byte. The first refresh-script context record includes the original UTF-8 BOM. No installed script or index is written or executed.

`check.py` is a standalone, bounded bytes-only exact-position unified-diff checker. It pins the new patch SHA-256, requires exactly the two named files, exact hunk counts, positions and context, and supports no fuzz, offset, renames, no-newline markers, or unterminated records. Untouched records are copied verbatim. It reads each input before and after; on any audit failure (including unsupported arguments, missing or changed inputs, or patch failure), stdout contains only fixed sanitized errors and false status fields, with no input or projected hashes and no partial results. On local success, input and candidate hashes are reported as bounded data only if both files apply and every before/after byte comparison succeeds. Observed equality does not rule out transient concurrent changes. It writes no files and never invokes the candidate scripts. `passed` and `global_passed` are always false and the CLI always exits 1, even when `local_apply` is true.

Run with indexed Python (use `-B` to avoid bytecode files), normally and with `-O`:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-tool-index-crlf-proposal-turn55/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-tool-index-crlf-proposal-turn55/check.py
```

## Observations

Tests cover BOM/CRLF, untouched bytes, LF/BOM mismatch, malformed counts/positions, duplicates, header-like body, and real CLI output in normal and optimized modes, including argument rejection and mocked missing, drift, and patch failures. Both actual modes returned `local_apply: true`, no errors, and exit 1. Inputs matched byte-for-byte before and after. Patch SHA-256: `bd8165c4cd22c09318f5ccaff030278c24736d26a2e16d292ed6575c4827596a`.

- `skills/scripts/lib/ToolDiscovery.ps1`: 4 hunks, original ranges 200–205, 842–848, 978–989, 995–1006; original SHA-256 `90b23fd17680349f6d14053835b6936bbb81e32b103725953e8ceb4654324eda`; projected SHA-256 `1416d5aa2a712e9f62cf274b77e0b9ed18cd29437ef2c7fed0ac35153444fb72`.
- `skills/scripts/refresh-tool-index.ps1`: 8 hunks, original ranges 1–7, 11–15, 51–56, 57–61, 84–90, 118–121, 146–151, 155–160; original SHA-256 `2439a5f12a5bfc1d7daf24e3371bd46773c70518d97359377ef0796379c1d236`; projected SHA-256 `d77514954ffe63209a058e46d6badfe481e582178b9f6bdf517ed06763b9cd40`.

These are strict textual projections, not proof of PowerShell syntax, safe behavior, trustworthy tools, actual compiler operation, firmware correctness, or global success. No git, patch utility, compiler, target, or other executable was run; only indexed Python was used for execution. No projected script was saved.
