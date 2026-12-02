"""Experiment index (Python-only, offline).

probe.py: full-file pinned static reference/source diagnostic; prints JSON and
    deliberately exits 1 with passed=false, including under python -O.
test_probe.py: source and BIN mutations, failure-safe snapshots and CLI tests.

The requested ota_dispatch_14686.inc does not exist; the actual call text is in
src/native/receive/ota_dispatch_1467a.inc.  The historical leaf definition is
in src/native/receive/state_leaf_reads.c under a different function name.  This
is not a proof of a source-level alias, linkage, or runtime reachability.
Full-file pre/post reads detect ordinary drift but are not atomic and cannot
detect a change restored between reads.  No original inputs are modified.

Run with Python: -B test_probe.py and -O -B test_probe.py.
"""
