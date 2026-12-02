# Outside-payload raw jump candidates (turn 23)

`scan.py` independently re-reads the pinned actual 76,800-byte `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`; the historical turn21 `candidates.json` is not read. Full-file SHA-256 before and after scanning: `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. A failed pre/post read or hash suppresses records. The BIN is mapped at 0x8000; all 38,400 halfword starts in [0x8000,0x1ac00) are scanned, including overlapping windows, with full 32-bit windows required. RV32 signed JAL/C.J/C.JAL displacements are added to the PC modulo 2^32. Filter: target in [0x14056,0x14c8a), source outside that same half-open interval.

Result: **4** raw candidates: JAL **2**, C.J **2**, C.JAL **0**. Bytes are in file order; displacement is signed decimal.

| Source | Target | Kind | rd | displacement | bytes | boundary |
|---|---|---|---:|---:|---|---|
| 0x8a48 | 0x14056 | JAL | 1 | 46606 | efb0e060 | confirmed conditional |
| 0x13cd2 | 0x14482 | C.J | 0 | 1968 | 45af | unresolved |
| 0x15248 | 0x14c68 | C.J | 0 | -1504 | 05b4 | unresolved |
| 0x16098 | 0x141a6 | JAL | 11 | -7922 | efe5ef90 | unresolved |

The 0x8a48 boundary is conditional only on the documented 0x888c entry and linear RV32C/32-bit walk in `../v4160-opaque-jal-boundaries-turn22/README.md`; it is not a reachability proof. All other boundaries remain unresolved. These overlapping byte patterns do not establish code versus data, calls, reachable edges, or a final complete CFG; indirect and other control-flow types are excluded.

Run using Python 3 standard library only:

```
python -B experiments/v4160-opaque-jal-outside-callers-turn23/scan.py
python -B -O experiments/v4160-opaque-jal-outside-callers-turn23/scan.py
python -B -m unittest discover -s experiments/v4160-opaque-jal-outside-callers-turn23 -v
python -B -O -m unittest discover -s experiments/v4160-opaque-jal-outside-callers-turn23 -v
```

Both scan commands deliberately exit 1 with global `passed: false` even when `bounded_scan_checks_passed: true`. `--bin PATH` can validate a copy. No target execution, hardware, compiler, source or previous experiment writes are involved.
