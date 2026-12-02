# D4EA fixed-PC source and byte witnesses

Offline, indexed-Python-only inspection. Run from any directory:

```text
python -B experiments/v4160-d4ea-bf66-formal-source-turn33/verify.py
python -B -O experiments/v4160-d4ea-bf66-formal-source-turn33/verify.py
```

Both intentionally report global `passed: false` and exit 1, including when the narrower `checks_passed` is true. Any input, guard, decode, mutation, or pre/post hash failure also fails closed. No compiler, generated source, target execution, or hardware is involved.

The actual pinned `src/native/receive/state_leaf_reads.c` defines `tsl9_state_leaf_entry_d4ea` as AUIPC a0,0x1ffff followed by a volatile uint16_t read at a0 - 1412 and ret. Immediately preceding `tsl9_state_leaf_entry_d4e0` uses the same upper immediate and a volatile uint8_t read at a0 - 1404. These are register-port private regions, not ordinary independently callable C; the inline AUIPC depends on its placement, so the original addresses below use the original PCs, not a compiled C placement.

Pinned BIN is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, mapped at 0x8000. The verifier extracts the opcode, registers, signed U and I immediates and load width directly from little-endian instruction bits. Fixed selected witnesses (not an exhaustive scan):

| AUIPC PC | load | signed immediate | fixed effective address | width |
|---|---|---:|---|---:|
| 0xd322 | lhu | -966 | 0x2000bf5c | 2 |
| 0xd468 | lhu | -1288 | 0x2000bf60 | 2 |
| 0xd472 | lhu | -1296 | 0x2000bf62 | 2 |
| 0xd4e0 | lbu | -1404 | 0x2000bf64 | 1 |
| 0xd4ea | lhu | -1412 | 0x2000bf66 | 2 |

All have U20 0x1ffff: effective address = `(AUIPC PC + sign_extend(U20 << 12) + sign_extend(I12)) mod 2^32`. Thus d4e0 and d4ea address adjacent *numerical locations* separated by two bytes despite different instruction PCs and immediates. These witnesses do **not** establish a shared C aggregate, actual RAM mapping/provenance, runtime values, execution, or behavior of surrounding code. D322's witness covers only its AUIPC/load pair, not its later instructions.

The complete source and BIN are independently read and hash-checked before and after checks, including on failure. The report includes sanitized per-input statuses and suppresses witness evidence on failure. In-memory known-source mutations and all eight single-bit mutations of every byte in the d4e0 and d4ea exact witness windows are rejected by the byte guard. The mutation checks do not modify either input; signed-address edge cases are synthetic arithmetic, not target execution.

Run regression tests with `python -B -m unittest discover -s experiments/v4160-d4ea-bf66-formal-source-turn33 -p "test_*.py"`.
