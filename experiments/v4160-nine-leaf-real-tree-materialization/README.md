# Nine-leaf real tree materialization (fail closed)

The reviewed `tree-delta-proof/audit.py` and `tree-materialization/audit.py` are read into memory, independently pinned here, then those **same bytes** are compiled and executed under non-main names. Their top-level code only defines imports, constants and functions; the guarded mains do not run. The reviewed `load`, `model`, `compare`, `units`, `validate`, `materialize`, and `verify` functions are used. The source-prep script is never executed: its pinned AST literal constants are extracted by the proof. No candidate file or build script is executed.

The previous proof validates the 440-file baseline against its pinned inventory, builds the 442-file candidate in memory and checks the constrained delta and 149-unit mapping. The manifest and ordinary guards remain baseline bytes, so this candidate is not a formally buildable tree or build approval. The synthetic materializer validates ASCII relative paths, Windows component safety, case/file-directory collisions and the existing 240-character component / 240 UTF-16 full-path limits before writing. It writes exclusively into a fresh TemporaryDirectory, checks lstat for links/reparse points, and compares the complete file/directory inventory and bytes; this audit additionally checks each readback SHA-256. The temporary tree is removed, not retained.

All proof dependencies (including both audit scripts, inventory, prep, leaf fragments, eight-leaf manifest and aggregate, attempt script, reference BIN, and every baseline file) are snapshotted before and after; baseline memory must equal the initial snapshot. These are non-atomic observations, not protection from concurrent mutation or TOCTOU. There is no OS sandbox or independently trusted root: pins and historical mapping are local receipts, not authorization; metadata, hardlinks, streams and transient changes are not proven. See the earlier proof README for mapping and reference limitations.

Replay (audits deliberately exit 1 with `passed:false`):

```
python -B experiments/v4160-nine-leaf-real-tree-materialization/audit.py
python -O -B experiments/v4160-nine-leaf-real-tree-materialization/audit.py
python -B experiments/v4160-nine-leaf-real-tree-materialization/test_audit.py
python -O -B experiments/v4160-nine-leaf-real-tree-materialization/test_audit.py
python -B experiments/v4160-nine-leaf-tree-materialization/test_audit.py
python -O -B experiments/v4160-nine-leaf-tree-materialization/test_audit.py
```

If the temporary root makes a full path exceed 240 UTF-16 code units, the unchanged materializer fails before writing; use a suitable shorter, trusted temporary root rather than relaxing policy. Symlink tests skip only when platform permission/support is unavailable. Mutation tests exercise internal guards on real candidate data without changing outer pins.
