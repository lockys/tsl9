# Offline RAM input identity probe

This is an independent, diagnostic-only wrapper around the existing fresh aggregate and bridge. It observes the real compiler and `ld.lld -r` invocation, checks the exact compiler/profile/source command, hashes the chosen freshly compiled provider, validates its ELF shape, rejects competing RAM sections or definitions in the other partial-link inputs, and records the input and output digests. The existing parent checks and gate remain unchanged. The bridge's captured combined object is checked against that receipt before the final-link replay.

A separately compiled alternate appends an ELF `.ident` marker and retains the same NOBITS storage and symbol shape. It replaces, rather than accompanies, the provider in an actual partial link. The existing RAM relocation checks accept that output, and a replay of the actual 85-fragment final link accepts its RAM placement and symbol; comparison against the separately selected trusted fresh-provider digest rejects it specifically for identity mismatch. This is performed for C and C++, baseline and candidate. Existing bridge and aggregate controls still run. The result is fail-closed and non-flashable, including the six existing parent comparison failures.

The trusted digest is chosen from this run's compiled input, not an independently authenticated compiler or source. This demonstrates **synthetic input identity**, not physical RAM ownership, firmware suitability or runtime behavior. Equal bytes cannot distinguish origins. Paths remain mutable; checking hashes before and after links and at handoff does not eliminate verification-to-link TOCTOU, malicious tool substitution, or unobserved changes during linker reads. Receipts describe this single-threaded instrumentation and temporary paths, not durable signed attestations. Do not use this as a formal gate.

Run on the configured host (override paths as needed):

```
python -B -m unittest discover -s experiments/v4160-ram-input-owner-next -p test_probe.py
python -OB -m unittest discover -s experiments/v4160-ram-input-owner-next -p test_probe.py
python -B experiments/v4160-ram-input-owner-next/probe.py --baseline <baseline-dir> --tool-dir <ndk-llvm-bin>
```

The CLI deliberately exits 1 even on an informational result. Set `TX_BRIDGE_BASELINE` and `TX_BRIDGE_TOOLS` for tests when the defaults in `test_probe.py` are unavailable.
