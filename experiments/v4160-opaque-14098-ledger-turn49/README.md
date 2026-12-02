# Conditional 0x14098 successor ledger

Static, independent manual bit extraction from the pinned V4.1.60 BIN (base 0x8000), not a target or ISA emulator. At 0x1473c, halfword 0xbab1 is C.J -1700 to 0x14098. This is conditional on reaching that instruction; no callee return or reachability is proved. The reference source `src/native/receive/ota_dispatch_1471a.inc` is a jump-site marker, **not** the target body. The actual formal target mapping is `src/native/receive/ota_epilogue_14098.inc`, whose instruction sequence is separately pinned and checked. Source instructions are aliases, not a claim of byte-exact assembly from this test.

| PC | bytes | operation | rd | rs1 | rs2 | immediate |
|---|---|---|---|---|---|---|
| 14098 | fa50 | c.lwsp | x1 | x2 | — | 188 |
| 1409a | 6a54 | c.lwsp | x8 | x2 | — | 184 |
| 1409c | da54 | c.lwsp | x9 | x2 | — | 180 |
| 1409e | 4a59 | c.lwsp | x18 | x2 | — | 176 |
| 140a0 | ba59 | c.lwsp | x19 | x2 | — | 172 |
| 140a2 | 2961 | c.addi16sp | x2 | x2 | — | 192 |
| 140a4 | 8280 | c.jr | x0 | x1 | — | 0 |

The first transfer is the indirect C.JR inclusive; its runtime destination is not established. Loads restore five words from the current stack frame and the stack pointer is increased by 192 before the transfer, conditional on execution and successful memory access. No assumptions about the frame contents or higher-level behavior are made.

All three full inputs are independently SHA-256 checked before and after, including argument and validation failures. CLI prints `passed: false` and exits 1 even on bounded success; `bounded_passed` indicates only this ledger. Tests cover every bit of each instruction and exact operand-bit semantics, opcode rejection, source mutations and pre/post failure paths. Run from this directory with the indexed Python interpreter:

```
python -m unittest -v
python -O -m unittest -v
python ledger.py
```

Use `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe` in place of `python`. No compile, hardware, target execution or old-file changes are required.
