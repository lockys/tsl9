# Both-switch guard proposal (turn 60)

`proposal.patch` is derived byte-for-byte from `../v4160-tool-index-crlf-proposal-turn55/proposal.patch`, replacing exactly one CRLF-terminated added record `+if ($NoVersion) {` with `+if ($NoVersion -or $NoCapabilityProbes) {`. All other bytes, including CRLF hunk bodies, are unchanged. SHA-256: `6f9432fb7dd4637edf86d66e48e5e6f0f1f2fef8d2f8dfae6860a5d6e1d8e015`.

`check.py` is standalone: it does not import or execute a prior checker or either PowerShell script. It pins both patch hashes, requires the unique exact replacement, and strictly applies both patches in memory at exact positions and context against the two installed scripts. It compares projections to ensure the only difference is the guard conditional. Each input is read before and after even on argument or verification failure; the report includes individual `before` and `after` SHA-256 values, or `null` when unreadable or too large. Changed/unreadable inputs suppress projections. Equality cannot exclude transient changes. `passed` and `global_passed` remain false and the CLI exits 1, including on local textual success. No actual patch application or script execution occurs.

Tests cover the actual projections, missing-either-switch mutants even with adjusted candidate hash, malformed context, duplicate hunks, failure-path pre/post reads, drift, and CLI failure semantics. Run with indexed Python (no bytecode writes):

```powershell
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-index-both-switch-proposal-turn60/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -OB experiments/v4160-index-both-switch-proposal-turn60/test_check.py
```

This is a static textual proposal, not evidence of PowerShell syntax or runtime behavior; behavior remains unexecuted. The proposed path safety checks are non-atomic and TOCTOU remains, including between checking a destination and writing it. This does not establish safe output handling or authorize running the proposal. No target, compiler, hardware, index, source, or global files are written.
