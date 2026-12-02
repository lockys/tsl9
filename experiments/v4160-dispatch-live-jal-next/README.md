# Live dispatch JAL observation

The initial attempt was blocked pending clarification of temporary ELF writes. The user subsequently permitted the unchanged original controls to overwrite their own diagnostic ELF and create mutated copies within a unique system-temp directory. The observer itself only reads the positive ELF and does not alter the bridge, link commands, or checks.

`observe.py` executes the original full-placement bridge and uses `sys.settrace` at the exact nested `observe` code object and `controls = {}` line, after the positive link and validations and before the original controls overwrite the output. It refuses an existing tracer, catches ordinary observer errors separately, and restores tracing even if the bridge raises. It reads one bytes snapshot into the existing `v4160-dispatch-final-jal-audit-next/audit.py` and compares the file hash immediately after audit. Observer errors, missing/duplicate paths, audit errors, and failed bridge checks fail completion. The bridge itself retains its existing subprocess instrumentation. The trace affects timing; no claim of zero perturbation is made.

## Results

Both `result.json` (Python optimize=0) and `result-optimized.json` (optimize=1) report four live positive observations, each from 85 dispatcher fragments and 76,800 compared bytes, with zero differing bytes and no PT_LOAD. All show PC `0x14738`, JAL bytes `ef 40 ef b1`, rd `x1`, displacement `-48354`, target `0x8a56`. Their positive ELF SHA-256 values match across the two runs:

| Profile | Path | SHA-256 |
|---|---|---|
| C | baseline | `6faf44777911d76c8c43ad08875cb70bda48a939f00a43c1608bb39e0145ff04` |
| C | candidate | `7b293ae6c44d2241b90e4943e32cf580213c7cb9ad479d64bfaee7e3bacc9b09` |
| C++ | baseline | `d29c6b904a898c2fbe15f505b637d952a72e4553c77e17f97b803e0455aa1fe7` |
| C++ | candidate | `a8be2d373bb2a8385902260bb69920a2fef6ed6eb574a486436b4567fab72d6a` |

The original per-path negative controls and dispatcher controls report success. The parent still has six mismatches, and the bridge remains `passed: false`, `flashable: false`. Alias numbers do not prove direct provider binding; BIN-derived data and zero PT_LOAD remain limitations. This is not runtime reachability, ABI, device, or firmware validation.

## Reproduction and tests

From the repository root, with the documented baseline and NDK paths available:

```
python -B experiments/v4160-dispatch-live-jal-next/observe.py > experiments/v4160-dispatch-live-jal-next/result.json
python -B -O experiments/v4160-dispatch-live-jal-next/observe.py > experiments/v4160-dispatch-live-jal-next/result-optimized.json
python -B -m unittest discover -s experiments/v4160-dispatch-live-jal-next -v
python -B -O -m unittest discover -s experiments/v4160-dispatch-live-jal-next -v
```

Both live runs completed, and both test modes passed four tests. Tests use valid synthetic ELF data with a legal changed JAL displacement or rd and confirm audit rejection; they do not change real diagnostic ELFs. They also validate both saved runs and reject missing/duplicate observations, altered JAL evidence, failed checks and controls, and verify trace cleanup after an exception. The evidence-field validator was strengthened after the saved live runs; both saved results passed the strengthened validator in both test modes.

The harness explicitly creates a unique directory under Windows `%LOCALAPPDATA%\Temp`, directs the original Python temp directories there, disables bytecode, and restores process temp settings. This is not an OS-enforced filesystem sandbox: external tool writes outside that directory were not independently monitored. The before/after hash applies to the audit interval only; the original controls subsequently overwrite their own temporary output as authorized. The existing inputs and formal files were not intentionally written. No Git or device operation was used.

Independent reviews identified the original temp-root, validation, metadata and documentation gaps, which were addressed; the remaining limitation is the lack of enforced write confinement or independent monitoring. The reviews were static and did not independently rerun the live links.
