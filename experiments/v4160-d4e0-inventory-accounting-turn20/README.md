# D4E0 inventory accounting — unavailable

**Fail closed: no verified historical D4E0 object is available from the examined inputs.** No symbol accounting, group membership, fixed raw expectations, or real-object mutation tests are claimed.

- `v4160-d4e0-split-reloc-turn15/README.md` describes a fresh temporary-session inventory, not retained objects. `v4160-d4e0-fresh-leaf-turn15/README.md` is disabled.
- `v4160-d4e0-symbol-delta-turn16/` contains only source, tests and cache; its probe builds objects inside a temporary directory. There is no persisted receipt or full object there to independently inspect. Its inventory or projections cannot substitute for original bytes.
- `tsl9-feature-state-records/build/native-v1/c/unit.o` is present, SHA-256 `f777d0ba792de8c8c20767a2940bd3d16ecf03bbe47da8b1c1cdc95841eb1f07`, matching that experiment's `build/native-v1/measurement.json`. Its `unit.d` identifies `feature_state_records.v1.c`, not the D4E0 unit `src/native/receive/state_leaf_reads.c`; indexed rabin2 symbol inspection found no D4E0 symbol. It must not be presented as the D4E0 object.

`python -B verify.py` and `python -O -B verify.py` always return exit 1 with both global and local checks false. The byte-string check is only a candidate diagnostic, not an ELF symbol inventory or proof of provenance. No compiler, target or hardware is invoked; no existing experiment or `src` is written. Real-object negative mutations and inventory analysis require verified historical original/split D4E0 ET_REL bytes and their regression pins.
