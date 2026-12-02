# 0x14098 frame provenance: bounded static evidence

Run with the indexed Python from the repository root:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-14098-frame-provenance-turn50/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-14098-frame-provenance-turn50/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-14098-frame-provenance-turn50/test_check.py
```

The whole 76,800-byte decoded V4.1.60 BIN (mapped at 0x8000) and the entire 522-byte epilogue source are independently length/SHA-256 pinned before inspection and again in a `finally` block, including failure paths. The decoder interprets the actual little-endian RV32 compressed opcode and operand bits, and compares each field against a separately transcribed table. The source check matches the exact consecutive quoted assembly instructions, not comments. The CLI always reports `passed: false` and exits 1 because the broader provenance claim remains unproven. `bounded_passed` separately reports whether the local checks and both snapshots succeeded; evidence is omitted on failure. Arguments are unsupported and rejected.

| PC | Bytes | Decoded instruction |
|---|---|---|
| 14056 | 31 71 | c.addi16sp sp, -192 |
| 14058 | 22 dd | c.swsp s0, 184(sp) |
| 1405a | 26 db | c.swsp s1, 180(sp) |
| 1405c | 4a d9 | c.swsp s2, 176(sp) |
| 1405e | 06 df | c.swsp ra, 188(sp) |
| 14060 | 4e d7 | c.swsp s3, 172(sp) |
| 14098 | fa 50 | c.lwsp ra, 188(sp) |
| 1409a | 6a 54 | c.lwsp s0, 184(sp) |
| 1409c | da 54 | c.lwsp s1, 180(sp) |
| 1409e | 4a 59 | c.lwsp s2, 176(sp) |
| 140a0 | ba 59 | c.lwsp s3, 172(sp) |
| 140a2 | 29 61 | c.addi16sp sp, 192 |
| 140a4 | 82 80 | c.jr ra |

The bounded prior candidate prologue has matching register/offset pairs and inverse 192-byte allocation. This is a static correspondence only: it does **not** establish that 0x14056 is a genuine function entry, uninterrupted control flow or reachability between these windows, that callees cannot mutate the frame, or that SP has the same value at both windows. Neither compilation, simulation, nor hardware execution is involved. Bit-mutation tests exercise actual instruction opcode, register, offset and allocation fields; source mutation and pre/post failure behavior are separately checked.
