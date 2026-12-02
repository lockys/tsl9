# Synthetic tree materialization exercise

`audit.py` writes only its hard-coded synthetic bytes to a `TemporaryDirectory`, using exclusive creation, validates portable relative ASCII paths and collisions, checks filesystem components for symlinks/reparse points, and rereads the complete file and directory inventory against frozen expected bytes. The temporary tree is cleaned up on failure as well as success. It does **not** read the repository, prior runs, or a formal image, and does not establish a 442-file tree. Connecting and independently verifying a pinned snapshot is still required before any 442-file claim.

Path policy is ASCII-only for relative names: non-ASCII, including DOS superscript-digit device variants, is rejected; ASCII DOS device bases are rejected even with spaces before an extension. Before opening any file, every component is limited to 240 ASCII characters and every absolute destination path to 240 UTF-16 code units, including the temporary root prefix and separators. These conservative Windows-oriented limits are an explicit exercise policy, not a universal filesystem guarantee.

This is not a defense against concurrent mutation or TOCTOU, nor an OS sandbox. The writer requires an empty destination and its caller must own cleanup; the script uses `TemporaryDirectory` for that purpose. No build, hardware, old entry point, or target is involved. The script reports `passed: false` and exits 1 intentionally, even if the synthetic checks succeed.

Run from this directory:

```
python -m unittest -v
python -O -m unittest -v
python audit.py
python -O audit.py
```

Tests exercise actual disk writes, inventory changes, invalid and colliding names, traversal, cleanup, and root, ancestor, file and directory symlinks where creation is permitted. Windows junctions are not independently tested; reparse-point detection is not proof of junction coverage. They do not establish safety under concurrent adversaries.
