# v4.1.60 selected ownership: checked snapshot, not a current build

This is a reproducible **assessment of one existing experimental aggregate**, not a fresh build or proof of current source coverage. All addresses below are original APP addresses and ranges are half-open. `coverage.json` enumerates every one of the 6,266 selected sections, its interval, input-object owner, prelink hash and conservative classification; it also lists every linked/reference mismatch address. Recompute it with the command below, writing only to a new file.

## Findings

The selected snapshot covers 73,672 of the reference's 76,800 address positions (95.9271% by positions). Its actual complement within `[0x8000,0x1ac00)` is `[0x14056,0x14c8a)` (3,124 bytes) and `[0x1a69c,0x1a6a0)` (4 bytes). These are **selection gaps**, not proof there is no source or executable code elsewhere. Covered spans are `[0x8000,0x14056)`, `[0x14c8a,0x1a69c)`, `[0x1a6a0,0x1ac00)`.

121 bytes in 31 sections are attributed to `src/native/receive/opaque_allowed_gaps.c`, whose source explicitly describes opaque selected image bytes. This is a lower bound for identifiable opaque carriers, not all raw-byte/assembly content. The remaining 73,551 bytes are deliberately **unclassified**: their object attribution to a `.c` path does not prove ordinary C, absence of assembly, code rather than data, or semantic recovery. The TX composite is labeled separately. No C-recovery percentage can be inferred. Unit paths are the current manifest's `curated_unit` labels, joined by object/section; the historical object is not cryptographically bound to the present source file merely by that join.

The saved experimental aggregate's selected prelink SHA-256 is `e3df31f5172384730127d87cf6c613f511c3f534c27ddbbe83b7c781edf7e9b9`, **not** the current mapping pin `dcd95ced1b18f7621ef0024aa83ba5b04074fc6056e7ae32b679143e33b88cba`. The saved diagnostic linked selection hashes to `66cbcf7ff1fc18e8fea357fa1bcc550e04e671b0dd8eb6bb3ebc9d33e3c3fb9c`, **not** current mapping pin `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54`. Thus this result must not be relabeled a verified current aggregate. The existing A968 experiment documents that this snapshot was a modified trial. No prior report's coverage or difference count is assumed.

Direct comparison of this particular saved linked selection against the hash-pinned v4.1.60 decoded reference found **97 different byte positions**; 93 are in `[0x8a56,0x8b6e)`, and four are at `0xa968`, `0xa969`, `0xa96e`, `0xa96f`. This is a direct comparison, not proof that differences are acceptable. Excluded reference bytes are not compared. The saved linked ELF is checked for section placement, but this script does not freshly link or prove it was produced by the aggregate; matching placements alone do not establish provenance. It does not establish executable behavior or hardware readiness.

## Reproduction and checks

From the checkout root, with Python 3.11 and no network:

```
python -I -B experiments/v4160-current-coverage-map-next/map.py > experiments/v4160-current-coverage-map-next/coverage-replay.json
python -I -B experiments/v4160-current-coverage-map-next/test_map.py -v
```

Use a **new** replay filename; shell redirection overwrites an existing file. The original invocation used `coverage.json`. On this checkout six tests passed, including in-memory mutations of an aggregate byte, section selection/count, duplicated ownership, and reference hash. These are focused guard tests, not independent validation of the ELF parser or linker. They do not modify inputs. A first duplicate-owner test selected an unselected unit and failed to trigger; it was corrected to duplicate an actually selected owner, after which all six passed.

Inputs: `src/source-build-manifest.json`, `src/compact-layout.json`, `scripts/source-build-support.py`, `src/native/tx_candidate/postpass/elf32.py`, the object tree and ELF under `experiments/v4160-a968-pinned-build/run-01/retry-output-3/baseline/selected/build/`, and `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`). The metadata function checks the current manifest/parser and 173 source-file hashes; mapping is pinned; selected objects must match the aggregate by name and bytes with unique owners, no overlap, expected count/size and experimental prelink digest. Relocations are not independently replayed. The ELF parser and source-build helper are existing checkout code and are trusted for this narrow diagnostic. Reference hash identifies bytes, not provenance.

A genuine current coverage assessment requires a fresh isolated source build whose prelink and linked digests satisfy the current mapping pins, and a fresh ownership/relocation join for that same build. The existing builder requires an external temporary output directory; this snapshot-only assessment did not run it. Do not substitute the stale 73,538 historical metric, the different R81 lineage, or this experimental trial as proof of current high-level C coverage. No network or device was used for this assessment.
