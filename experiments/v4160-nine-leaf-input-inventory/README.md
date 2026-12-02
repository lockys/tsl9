# Preliminary nine-leaf input inventory — INCOMPLETE

This read-only preliminary tool is **not** the requested full inventory or an approval. It always reports `passed:false` and exits 1. The local SHA-256 observations in `inventory.py` are receipts, not an external trust root. Only the two retained argv files and the eight-leaf manifest are read; no build, image, historical run modification, or hardware access is performed.

Both pinned argv files contain 306 complete JSONL records: 298 named clang, 4 objcopy, 4 linker. This counts recorded helper calls only, not all OS calls or successful execution. The eight-leaf manifest has 133 native units and 13 data units. The child claims 149 inputs per language, but these counts alone do **not** establish distinct inputs or source-to-object-to-link associations. Historical temporary tree and build objects are not established to exist; their contents and hashes cannot be verified from argv alone.

The JSON output now lists every one of the first 298 recorded compile-shaped rows with line number, language, lexical root-relative source and output. Each language has 149 entries, 149 distinct outputs and 149 distinct sources in both receipts; the normalized row lists match. The recorded absolute Windows paths are validated lexically, without resolving, probing existence, or rewriting historical files. The basename counts are untrusted labels, not tool identity. This is an argv receipt, not an OS trace or evidence that any command succeeded.

This is a **bounded partial analysis**, not a complete guard: the locally pinned eight-leaf manifest supplies 146 expected unit/source mappings; the three additional units per language are explicitly unresolved, not approved. It is not the requested independently derived pinned seven-leaf plus nine additions policy. Extra unknown units are reported unresolved rather than rejected. Mutation tests operate on actual recorded bytes in memory for both runs, but do not cover the complete option, flag, reorder, association, or unknown-record policy. The last eight records are not validated as link/objcopy tasks. No conclusion about those outstanding checks should be inferred.

```
python -B experiments/v4160-nine-leaf-input-inventory/test_inventory.py
python -O -B experiments/v4160-nine-leaf-input-inventory/test_inventory.py
python -B experiments/v4160-nine-leaf-input-inventory/inventory.py
python -O -B experiments/v4160-nine-leaf-input-inventory/inventory.py
```
