# Independent static ledger: 0x14696–0x146a8

Reads the fixed V4.1.60 BIN (PC = file offset + 0x8000) and the actual `src/native/receive/ota_dispatch_1467a.inc`, without importing prior helpers. Both whole files are SHA-256 pinned before, at snapshot, and after analysis. The eight contiguous source assembly lines are checked exactly; this is textual correspondence, not a build proof. Only this 22-byte window `[0x14696, 0x146ac)` is decoded. The last instruction starts at 0x146a8 and ends at 0x146ac.

| PC | raw integer | op | fields / memory |
|---|---|---|---|
| 14696 | 4716 | c.lwsp | x14 ← word [x2+68] |
| 14698 | fffc06b7 | lui | x13, 0xfffc0000 |
| 1469c | 0ff68693 | addi | x13, x13, signed 255 |
| 146a0 | 8f75 | c.and | x14, x14, x13 |
| 146a2 | 07a2 | c.slli | x15, x15, 8 |
| 146a4 | 8fd9 | c.or | x15, x15, x14 |
| 146a6 | c2be | c.swsp | word [x2+68] ← x15 |
| 146a8 | e43f80ef | jal | x1, signed PC-relative -29118 (target 0xd4ea) |

Registers and word memory operations are 32-bit; addresses wrap modulo 2^32. Unsupported encodings and truncation fail closed. Tests flip every bit in the actual window against the actual guard and exercise synthetic signed/shift cases and pin failures. This is static decoding, not proof of reachability, memory validity, runtime behavior or source-to-BIN build equivalence. No target execution, emulation, compilation, or hardware is involved.

Run `python -B test_ledger.py` and `python -O -B test_ledger.py` from this directory. `ledger.py` always reports global `passed: false` and exits 1, including on bounded success and under `-O`.
