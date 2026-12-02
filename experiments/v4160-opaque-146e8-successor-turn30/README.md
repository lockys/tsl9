# 0x146e8 conditional successor

Static analysis of the pinned `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` mapped at 0x8000. The actual call at 0x146e4 is `ef 80 ff c3`, `jal x1, 0xd322` (immediate -29634); its link is 0x146e8. Only if that callee returns there is the following a possible successor. Callee behavior, ABI preservation, memory contents and reachability are unknown.

| PC | bytes | instruction |
|---|---|---|
| 146e8 | 0d 89 | c.andi x10, 3 |
| 146ea | 93 17 c5 01 | slli x15, x10, 28 |
| 146ee | 16 45 | c.lwsp x10, 68(x2) |
| 146f0 | 37 07 00 d0 | lui x14, 0xd0000 (shifted immediate 0xd0000000) |
| 146f4 | 7d 17 | c.addi x14, -1 |
| 146f6 | 79 8d | c.and x10, x14 |
| 146f8 | 5d 8d | c.or x10, x15 |
| 146fa | aa c2 | c.swsp x10, 68(x2) |
| 146fc | ef 80 5f de | jal x1, 0xd4e0 (immediate -29212); stop |

The independent inline bounded decoder fails closed on unsupported encodings, truncation or limit exhaustion and stops at the first control transfer. It does not execute or emulate instructions. Encoded x2-relative operands do not establish runtime addresses or values. Tests compare independently transcribed rows and mutate actual operand bits.

Full SHA-256 pins before and after: BIN `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; source snapshot `src/native/receive/ota_dispatch_146ac.inc` `99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466`. The analyzed BIN copy is also hashed; source is not a decoding oracle. Pins are local, not authenticity proof, and checks are not atomic. Failures emit no partial JSON.

Run from this directory: `python -B -m unittest -v` and `python -B -O -m unittest -v`. `python -B survey.py` and `python -B -O survey.py` output JSON on bounded success, with `bounded_passed: true`, global `passed: false`, and exit 1 deliberately.
