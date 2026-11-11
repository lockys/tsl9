# Scheduler integration scope (2026-11-11)

The committed scheduler experiment from 994b0388 is already present in the current main tree: see `experiments/tsl9-scheduler/`, `src/native/receive/scheduler.c`, and the adjacent evidence and checks. Its static reconstruction covers 9124–9250; the original report describes unresolved providers and conditional resident references. It is not proof of installed ROM identity, hardware behavior, or flash readiness.

This integration retains main's `src/source-manifest.json` and three source README files byte-for-byte. The experiment is documented separately and is not added to or covered by the historical manifest/seal. Existing historical receipts and their recorded hashes are not replaced or regenerated; current-tree hashes or new receipts must not be represented as historical proof. See `README.md` in this directory for the evidence boundaries and prerequisites for replay.
