# D472 caller seam: bounded offline source audit

This is a read-only, hash-pinned inspection of the selected source graph, not a fresh compilation or a proof of a completed integration. `pins.json` fixes the exact source, mapping and build-script bytes reviewed. `audit.py` checks their hashes, selected manifest fields and literal source fragments, then prints a summary of the reviewed snapshot. Fragment checks are textual fingerprints, not control-flow or semantic verification; after changing inputs and pins, a fresh manual review is required. It does not invoke the build scripts or tools. Hashes establish identity relative to this local snapshot, not trust or provenance; the pins and scripts must themselves be reviewed.

## Findings

* `src/source-build-manifest.json` selects `state-events` under `ring-bank` and `state-leaf-reads` under `queue-consumer-a0-a5`. The aggregate requests both language modes, but this audit does not validate either profile's flag lists or mode entries. `state_events.c` contains an `R_RISCV_JAL` relocation to `tsl9_events_external_d472`; `state_leaf_reads.c` defines `tsl9_state_leaf_entry_d472`. In the compact-map aggregate, `src/compact-layout.json` maps the former to the latter, and `scripts/verify-source-aggregate.py` passes symbol-to-symbol `--defsym` aliases in an LLD relocatable link and checks equal section index and value. This is the build script's selected candidate-alias resolution, not a freshly observed link in this audit. It is distinct from a hard-coded address. It does not establish that a replacement C leaf is compatible.
* `ota_dispatch_146ac.inc` calls `tsl9_dispatch21_leaf_d472`. `scripts/source-ota-epilogue.py` checks the standalone fragment's relocation at offset `0x16` (type 17), then links with `--defsym=tsl9_dispatch21_leaf_d472=0xd472`. This supplies a numeric address, not an alias to the selected C provider. `scripts/build-v4160-source-candidate.py` compiles that fragment separately, compares the resulting 60 bytes with `raw[0][0x656:0x692]`, and splices those bytes into the candidate. The dispatcher include is not a selected native unit in the manifest. The compact layout excludes `[0x14056, 0x14c8a)`, which contains `0x146ac`; do not infer a compact aggregate provider binding from the standalone witness. Other graphs and excluded code remain unknown.
* Prior `experiments/v4160-d472-formal-profile-feasibility/README.md` reports that its isolated C candidate did not match reference bytes under the selected leaf profile. This audit does not replay or independently verify that experiment.

## Replay

From the repository root, using Python 3 (no third-party packages):

```
python -B experiments/v4160-d472-caller-seam-local/audit.py
python -B experiments/v4160-d472-caller-seam-local/test_audit.py
python -B -O experiments/v4160-d472-caller-seam-local/audit.py
python -B -O experiments/v4160-d472-caller-seam-local/test_audit.py
```

Negative tests mutate in-memory inputs, including re-pinned mutations to exercise selected manifest and literal-fragment checks, and test inventory and hash drift. These checks can be satisfied by dead code or comments and are not semantic guards. They do not change project inputs. Explicit checks, not Python `assert`, enforce the audit under optimization.

## Limits

This is a bounded textual and manifest audit, not an ELF relocation inspection, current link run, whole-graph proof, or verification of every transitive input. Only the audit's ten-file input inventory is pinned; the build's full inventory and transitive dependencies are not verified. It does not establish ABI, calling convention, RAM ownership, runtime behavior, complete BIN equivalence, or a flashable image. No target code is executed, emulated, installed or flashed. No network access is intentionally used; filesystem isolation is not enforced. Pure-C integration remains open.
