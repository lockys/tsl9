# Turn 56: static proposal control-flow template audit

This read-only audit pins the full bytes of the turn 55 patch, its imported diff checker, and both installed source scripts before and after the audit. It applies the exact-position diff in memory and pins both complete projected scripts. Success requires the exact textual templates below, each once, in addition to those full-file hashes. On failure no hashes or partial projection are returned. The imported Python checker is trusted audit code, not an independently authenticated dependency; its pin is checked after import. Equal snapshots cannot exclude transient changes.

Static inspection of the pinned projection:

- `Version = if ($NoVersion) { $null } else { Get-ReverseToolVersion -Spec $spec }` places the version call in the false branch.
- `Get-ReverseCapabilityState -Name $name` is in the false branch of the report's `NoCapabilityProbes` conditional. The refresh script's other capability call occurs inside a loop whose iterable is empty in the true branch. Refresh forwards both switches to the report.
- The fallback-path `Add-ReverseProcessPath` call is inside the `-notin @('clang', 'ld.lld')` branch. This is a claim about that named-tools fallback path, not a guarantee that the full refresh never mutates PATH: other tools retain the original behavior.
- Switches default false: without them the source's version and capability calls remain enabled, and default output paths remain in use. `-NoVersion` alone does not suppress capability probes. The proposal is not installed and this audit does not recommend executing it.

These exact-text, AST-equivalent templates describe the specific expressions and ordering, **not a PowerShell parser or complete control-flow proof**. No patch, projected script, PowerShell, compiler, network, or hardware is executed; no projected script is written. The audit cannot establish runtime safety, tool trust, compiler functionality, or global success. `passed` and `global_passed` are always false; CLI exit is always 1 even for a successful local audit.

Tests mutate the actual patch (removing each report guard, reversing the capability loop guard, and reversing the named-tool PATH guard), apply each mutation in memory and repin both patch and projection so template rejection is independently exercised. Additional tests cover pin mismatch, input drift, missing input, unsupported arguments, and CLI status.

Run with indexed Python, normal and optimized (the test includes both CLI modes):

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-index-proposal-controlflow-turn56/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-index-proposal-controlflow-turn56/test_check.py
```

Both test runs passed. Input and projected SHA-256 pins are recorded in `check.py`; successful CLI JSON reports all before/after hashes and projection hashes.
