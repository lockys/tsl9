# Dispatcher → TX symbol binding: incomplete diagnostic

This directory does **not** contain the requested symbol-retargeting experiment. No dispatcher relocation was changed or linked to `tsl9_filter_external_8a56` here. In particular, the existing address-backed alias result is not evidence of native symbol binding.

## Fresh baseline checks

From the repository root, using `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`:

```text
python.exe -B -m unittest discover -s experiments/v4160-fresh-tx-dispatch-bridge-next -p test_placement_next.py
Ran 8 tests in 204.928s
OK
python.exe -O -B -m unittest discover -s experiments/v4160-fresh-tx-dispatch-bridge-next -p test_placement_next.py
Ran 8 tests in 207.775s
OK
```

These are tests of the **existing** bridge, not of the requested new experiment. `-O` is Python optimization, not a different compiler optimization profile. See the bridge's `PLACEMENT-NEXT.md` for the scope and limitations of those checks.

## Remaining work and obstacle

The bridge's placement observer and its link command are nested inside `_run_lane`; the existing public interface does not expose a hook to substitute the dispatcher object and remove just the old alias while retaining the original graph. A safe implementation needs an isolated adapter or refactoring that preserves the original observer, validates the unique relocation and all other records and fragment bytes, and independently verifies the final JAL and native TX symbol ownership. It also needs actual missing/duplicate-provider and wrong-symbol/addend controls in the modified graph. None of those checks was implemented or run here; the baseline test results cannot substitute for them.

The six documented parent comparison mismatches remain. No ABI, runtime, physical ownership, device or flashability claim follows. No device or Git operation was used.
