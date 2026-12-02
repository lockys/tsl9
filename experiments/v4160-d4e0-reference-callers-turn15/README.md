# V4.1.60 d4e0 reference callers (turn 15)

Local, read-only static evidence, inspired by turn 10. BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`: 76800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Three formal source files are pinned by SHA-256 in `probe.py`; pins do not authenticate provenance. Assumed little-endian RV32 mapping file offset zero to 0x8000, [0x8000,0x1ac00), not established load mapping.

Exhaustive halfword-aligned raw scan of fully contained 32-bit JAL to 0xd4e0 finds exactly 0x13870 `ef901fc7` (rd x1, signed displacement -25488), and 0x146fc `ef805fde` (rd x1, -29212). Both calculate 0xd4e0. Full pinned vicinity windows begin 0x1386c and 0x146e8 and include each call and subsequent bytes; see `WINDOWS`. Adjacent AUIPC/LUI + LBU/SB scan with matching nonzero base gives exactly 0xd4a8 (LBU x13, -1348), 0xd4c0 (SB x15, -1372), 0xd4e0 (LBU x10, -1404), all AUIPC and all computing 0x2000bf64 modulo 2^32. These are bit-pattern candidates, not proof of executed instructions or actual callers.

Conditional instruction-length walks start at formal reconstruction labels `tsl9_events_1386c` in `state_events.c` and `tsl9_ota_dispatch_146e8` in `ota_dispatch_146e8.inc`: lengths to the respective JAL are [4] and [2,4,2,4,2,2,2,2]. These only show the call aligns *if* each source-labelled entry is a real BIN instruction boundary, under the assumed RISC-V length encoding. Source is reconstruction, not independent proof of BIN boundary, reachability, execution, or caller identity; `confirmed_code` deliberately remains empty. The walk does not validate semantics or control flow.

Scans do not cover indirect calls, compressed calls, nonadjacent address formation, other mappings or runtime changes. No target execution, hardware use, or modifications of BIN, source or old experiments.

## Verify

```
python -B experiments/v4160-d4e0-reference-callers-turn15/test_probe.py
python -OB experiments/v4160-d4e0-reference-callers-turn15/test_probe.py
python -B experiments/v4160-d4e0-reference-callers-turn15/probe.py
python -OB experiments/v4160-d4e0-reference-callers-turn15/probe.py
```

Probe always exits 1 with top-level `passed: false`; successful bounded checks set `bounded_scan_checks_passed: true`. Tests mutate each byte of pinned actual BIN windows in memory, exercise identity failures, exact decoded fields, bounds and conditional walks. Checks use exceptions, not assertions removed by `-O`.
