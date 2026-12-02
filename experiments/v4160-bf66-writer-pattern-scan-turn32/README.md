# BF66 raw writer-pattern scan (turn 32)

## Index

- `scan.py`: standalone Python standard-library scanner and JSON CLI.
- `test_scan.py`: independent synthetic encoding fixtures, pin-drift and CLI tests.

Run `python -B experiments/v4160-bf66-writer-pattern-scan-turn32/scan.py`. It intentionally reports global `passed: false` and exits 1, even when the bounded scan succeeds. Run tests with `python -B -m unittest discover -s experiments/v4160-bf66-writer-pattern-scan-turn32 -v` (also with `-O`).

The sole scanned/trusted input is the complete 76,800-byte `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, mapped at 0x8000. Full bytes and hashes are checked before and after scanning; failed pins, length or drift invalidate the bounded result. No other source is trusted.

Each complete 12-byte raw window at a halfword-aligned address is considered, partitioned into 4-byte-aligned and 2-byte-only aligned starts. It requires three consecutive, adjacent 32-bit byte encodings (with no inference about runtime order or execution): AUIPC or LUI to nonzero rd, ADDI with rd and rs1 equal to that register, then SH with rs1 equal to that register (rs2 unrestricted). Signed U/I/S immediates are added modulo 2^32, using the first instruction's PC for AUIPC. All exact 0x2000bf66 matches, including an empty list, are returned.

The pinned scan yielded **0 matches**, among 19,198 word-aligned and 19,197 halfword-only windows. These are raw encoding patterns, not proof that bytes are code, reachable CFG, executed instructions, valid memory or actual writers. No writer completeness is claimed; other writers remain unknown. No target ISA execution or emulation is performed.
