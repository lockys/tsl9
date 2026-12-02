# v4.1.60 opaque-gap entry raw pattern scan

`scan.py` maps the pinned 76,800-byte `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` at address `0x8000` and checks the SHA-256 of the **entire** file (`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`) before scanning. Every halfword start in `[0x8000,0x1ac00)` is considered, including overlapping windows; a 32-bit window must fit completely within that range. Targets use signed PC-relative displacement with RV32 modulo-2^32 addition and the half-open filter `[0x14056,0x14c8a)`.

`candidates.json` is a historical raw result generated before the post-scan guard changes; it has not been overwritten. It contains 69 candidates (24 JAL, 41 C.J, 4 RV32 C.JAL), with numeric addresses, signed displacements, destination register and little-endian instruction bytes. Numeric JSON addresses are decimal. The known caller `0x8a48 -> 0x14056`, described in `../tsl9-ota-dispatch-14056/README.md`, is checked exactly against pinned bytes and decoded operands.

**These are patterns, not established control-flow edges.** Code versus data and instruction boundaries are unresolved; overlapping windows include non-instruction starts. Conditional branches, indirect jumps/calls and other control flow are not enumerated. This is not a complete indirect or direct CFG, nor proof of reachability.

Run with Python 3 (standard library only):

```
python -B experiments/v4160-opaque-gap-entry-scan-turn21/scan.py
python -B -m unittest discover -s experiments/v4160-opaque-gap-entry-scan-turn21 -v
python -B -O -m unittest discover -s experiments/v4160-opaque-gap-entry-scan-turn21 -v
```

The optional `--bin PATH` allows verifying a copy. The entire file is read and checked again immediately before candidates are published; a failed read or mismatch suppresses candidates and sets `bounded_scan_checks_passed: false`. Even a successful bounded scan reports `passed: false`, `bounded_scan_checks_passed: true`, and exits 1 (also under `-O`); it does not establish complete control flow. Tests cover exact independent instruction-bit weights, register mutations, positive/negative/extreme offsets and wrap, scan boundaries, the known caller, and a real full-file hash drift outside the scan range. No firmware is executed or modified.
