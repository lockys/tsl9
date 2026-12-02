# 0x8a56 fallthrough: bounded static decode

The pinned BIN is mapped at 0x8000. `0x8a5a: 63e9d710` decodes as `bltu x15,x13,+274` (target 0x8b6c); the following table decodes its syntactic fallthrough through the first control transfer, inclusive. These are instruction fields, not simulated effects or proof of reachability. Stack offsets are relative to the x2 value at each instruction; no absolute addresses or runtime stack state are asserted.

| PC | raw bytes | instruction |
|---|---|---|
| 0x8a5e | 0111 | c.addi x2,x2,-32 |
| 0x8a60 | 22cc | c.swsp x8,24(x2) |
| 0x8a62 | 26ca | c.swsp x9,20(x2) |
| 0x8a64 | 4ac8 | c.swsp x18,16(x2) |
| 0x8a66 | 4ec6 | c.swsp x19,12(x2) |
| 0x8a68 | 06ce | c.swsp x1,28(x2) |
| 0x8a6a | 03d76109 | lhu x14,150(x3) |
| 0x8a6e | 2a89 | c.mv x18,x10 |
| 0x8a70 | 3684 | c.mv x8,x13 |
| 0x8a72 | b284 | c.mv x9,x12 |
| 0x8a74 | ae89 | c.mv x19,x11 |
| 0x8a76 | 6310a702 | bne x14,x10,+32 → 0x8a96 |

Source correspondence for this block is **unknown**. The pinned `gatt_ingress_native.c` contains a caller relocation to 0x8a56, not the target block; no source marker is represented as covering it. Both complete source and BIN are pinned and checked before and after even on failures. Evidence is suppressed on any error. The CLI deliberately reports global `passed: false` and exits 1 even when `static_checks_passed` is true; it accepts no arguments. No target execution, ISA simulation, hardware or compilation is performed.

Use indexed Python for normal and optimized tests:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a56-fallthrough-turn45 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a56-fallthrough-turn45 -v
```
