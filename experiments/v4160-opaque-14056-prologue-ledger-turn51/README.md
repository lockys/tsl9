# 0x14056 entry prologue: offline ledger

Reference: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, 76800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Image maps file offset 0 to PC 0x8000; thus PC 0x14056 is file offset 0xc056. Source is exactly `src/native/receive/ota_entry_14056.inc`, identified by `experiments/tsl9-ota-entry-source/README.md` and `scripts/source-ota-epilogue.py`'s `compile_entry`; SHA-256 `33be2af04d9e54520c8b748c9a5d3efe66b1948fb7c3aa5483a933c605348e10`.

| PC | bytes (little endian) | decoded | effect |
|---|---|---|---|
| 14056 | 31 71 | c.addi16sp sp,-192 | allocate 192 bytes |
| 14058 | 22 dd | c.swsp s0,184(sp) | save x8 |
| 1405a | 26 db | c.swsp s1,180(sp) | save x9 |
| 1405c | 4a d9 | c.swsp s2,176(sp) | save x18 |
| 1405e | 06 df | c.swsp ra,188(sp) | save x1 |
| 14060 | 4e d7 | c.swsp s3,172(sp) | save x19 |
| 14062 | 93 07 50 05 | addi a5,zero,85 | first non-prologue instruction |

All offsets are byte offsets from the adjusted SP; the five aligned four-byte slots occupy [172,192). The first non-prologue instruction is explicitly checked, not classified as a save. This is a bounded ledger starting at the previously evidenced entry, not an inference that subsequent bytes mark a function boundary; it does not scan for or match an epilogue or claim runtime pairing.

`ledger.py` uses its own bit extraction against manually fixed PC/raw/field records, verifies the actual quoted source instruction block, pins both full inputs before and after even when checks fail, and tests in-memory changes to genuine instruction opcode/register/immediate bits plus the quoted source instruction. No source, reference, old experiment, hardware, target code or compiler is modified or executed. The decoder is deliberately restricted to these instruction forms; equality with pinned bytes does not independently prove source compilation or hardware behavior.

Run with indexed Python:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-opaque-14056-prologue-ledger-turn51/ledger.py
```

The CLI always reports global `passed: false` and exits 1: this bounded ledger does not establish a global pass. `bounded_passed` reports the outcome of the ledger checks separately. Add `-O` before the script to test optimized mode; `--fail` exercises a bounded failure, and unsupported arguments are rejected. All mutations are in memory.
