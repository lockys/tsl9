# 0x146ac conditional successor: static byte survey

Input: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, mapped at 0x8000, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Full input is pinned and checked before, during, and after analysis. No source file is used.

| PC | bytes (file order) | static instruction |
|---|---|---|
| 146a8 | ef 80 3f e4 | jal x1, 0xd4ea (offset -29118); link 0x146ac |
| 146ac | 13 75 f5 3f | andi x10, x10, 1023 |
| 146b0 | 93 17 25 01 | slli x15, x10, 18 |
| 146b4 | 16 45 | c.lwsp x10, 68(x2), stack read |
| 146b6 | 37 07 04 f0 | lui x14, 0xf0040000 (shifted immediate) |
| 146ba | 7d 17 | c.addi x14, -1 |
| 146bc | 79 8d | c.and x10, x14 |
| 146be | 5d 8d | c.or x10, x15 |
| 146c0 | aa c2 | c.swsp x10, 68(x2), stack write |
| 146c2 | ef 80 1f db | jal x1, 0xd472 (offset -29264); stop |

This is a conditional static successor, not proof of execution, instruction reachability, return, register values or memory contents. The callee at 0xd4ea may not return, and may write memory or clobber registers. Direct sp-relative accesses are classified as stack accesses; any other memory address is unresolved. No target execution or simulation is performed. The decoder only accepts the limited instruction forms needed for this window and fails closed for unsupported encodings or truncation.

Run from this directory: `python -B -m unittest -v` and `python -B -O -m unittest -v`. `python -B survey.py` (also with `-O`) prints `bounded_passed: true`, `passed: false` and exits 1 even on a successful bounded survey. Failures print no partial result or input-derived errors.
