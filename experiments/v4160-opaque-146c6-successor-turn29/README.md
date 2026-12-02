# 0x146c6 conditional successor: bounded static survey

The actual reference `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` is mapped at 0x8000 and pinned to SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The relevant formal source snapshot `src/native/receive/ota_dispatch_146ac.inc` is independently pinned to `99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466`. Both are checked before and after analysis; the analyzed BIN bytes are separately checked. Source is not used to decode or as an oracle. These local pins are not external authenticity proof; checks are not atomic.

The JAL at 0x146c2 encodes signed J immediate -29264, target 0xd472, and link PC 0x146c6. The following is an independently transcribed local listing, checked by tests, not decoder input:

| PC | raw little-endian bytes | instruction |
|---|---|---|
| 146c6 | 96 47 | c.lwsp x15, 68(x2), stack word read |
| 146c8 | 13 17 e5 01 | slli x14, x10, 30 |
| 146cc | 09 81 | c.srli x10, 2 |
| 146ce | 8a 07 | c.slli x15, 2 |
| 146d0 | 89 83 | c.srli x15, 2 |
| 146d2 | d9 8f | c.or x15, x14 |
| 146d4 | be c2 | c.swsp x15, 68(x2), stack word write |
| 146d6 | a6 47 | c.lwsp x15, 72(x2), stack word read |
| 146d8 | 13 75 f5 07 | andi x10, x10, 127 |
| 146dc | 93 f7 07 f8 | andi x15, x15, -128 |
| 146e0 | 5d 8d | c.or x10, x15 |
| 146e2 | aa c4 | c.swsp x10, 72(x2), stack word write |
| 146e4 | ef 80 ff c3 | jal x1, 0xd322; first control transfer, stop |

This is only a conditional static successor, not a trace or reachability proof. The callee may not return, may violate stack ABI conventions, clobber registers or affect memory in unknown ways. No register, effective address, or memory values are inferred. Stack classifications describe encoded x2-relative operands, not proven runtime stack locations. The inline decoder supports only a limited RV32IMAC subset, and stops at the first unsupported encoding or control transfer; it never executes or emulates target instructions.

From this directory run `python -B -m unittest -v` and `python -B -O -m unittest -v`. Run `python -B survey.py` (also `-O`) for JSON. A successful bounded survey deliberately reports `bounded_passed: true`, global `passed: false`, and exits 1. Pin or analysis failures emit no JSON. Tests mutate actual encoded operand fields and test both post-hash failures; no other experiment is imported or executed.
