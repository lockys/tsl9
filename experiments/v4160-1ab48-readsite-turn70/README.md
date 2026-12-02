# V4.1.60 0x1ab48 read site: independent bounded field check

This is an independent raw-byte check of an already known result, not a new semantic discovery. The input is the pinned decoded BIN at `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`: length 76800, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, file offset 0 corresponds to address 0x8000.

Each instruction is sliced separately and checked for its own exact bytes, width and decoded fields. The checked sequence is `83c7010b` (LBU a5,176(gp)), `13971700` (32-bit SLLI a4,a5,1), `97170100` (AUIPC a5,0x11), `9387a79f` (ADDI a5,a5,-1542), `ba97` (16-bit C.ADD a5,a4), and `83d70700` (LHU a5,0(a5)). The PC-relative arithmetic is 0xa14e + 0x11000 - 1542 = 0x1ab48. Selected field-bit mutations must not match the expected decode. The first eight actual BIN data bytes at 0x1ab48 are checked bytewise as `96 00 b4 00 6a ff 4c ff`.

This only establishes static encodings and the selected bytes, not an index bound, reachable execution, runtime values, or the extent of a table. It does not run the target, simulate an ISA, compile code, or use hardware. Pre/post snapshots report the full-image hash, length and actual checked bytes even on image-check failure; all local checks are booleans. `local_checks_passed` is true only when every local check succeeds; invalid arguments make it false. The global `passed` is always false and the exit status is always 1, even when the bounded local checks succeed: these checks do not establish global approval. `--bin PATH` permits negative testing of a copy; it cannot override the pin.

Run from the repository root:

```text
python -I -B experiments/v4160-1ab48-readsite-turn70/proof.py
python -I -OB experiments/v4160-1ab48-readsite-turn70/proof.py
python -I -B experiments/v4160-1ab48-readsite-turn70/test_proof.py
```

The script requires isolated mode before importing standard-library modules; without `-I` it fails immediately. The tests invoke both actual isolated CLI variants and mutated image copies.
