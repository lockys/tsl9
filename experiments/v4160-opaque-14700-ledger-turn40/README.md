# 0x14700 bounded static ledger

This offline decoder reads the pinned V4.1.60 BIN at load base 0x8000 and the pinned `src/native/receive/ota_dispatch_146e8.inc`; both full SHA-256 hashes are checked before and after the survey, including failure paths. Each input has an independent `pre` and `post` pin status in the JSON; any failure suppresses partial ledger output. The formal source must contain the exact contiguous ordered preceding marker and nine target instructions. The previous instruction is independently checked as JAL x1 from 0x146fc to 0xd4e0. Assuming that call returns to 0x14700, and that this is an instruction boundary, the following fixed records cover the sequential bytes through the first transfer inclusive. Neither assumption establishes reachability or any callee behavior.

| PC | bytes | instruction |
|---|---|---|
| 14700 | 13 75 f5 07 | andi x10,x10,127 |
| 14704 | 93 17 75 00 | slli x15,x10,7 |
| 14708 | 26 45 | c.lwsp x10,72(x2), 32-bit load |
| 1470a | 71 77 | c.lui x14,-16384 (signed immediate -4 shifted 12; 32-bit value 0xffffc000) |
| 1470c | 13 07 f7 07 | addi x14,x14,127 |
| 14710 | 79 8d | c.and x10,x14 |
| 14712 | 5d 8d | c.or x10,x15 |
| 14714 | aa c4 | c.swsp x10,72(x2), 32-bit store |
| 14716 | ef b0 5f 97 | jal x1,0x1008a (displacement -18060; link 0x1471a) |

Only the encountered forms and their operand variants are decoded; unsupported, reserved, truncated or unexpected bytes fail closed. `EXPECTED` is a fixed independent record list, not generated from the decoder. The tests mutate individual semantic bits and check exact changed operands as well as the window guard. No target execution, simulation, hardware, or compiler is involved.

Run from this directory with indexed Python `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`: `python -B -m unittest -v` and `python -B -O -m unittest -v`. The no-argument CLI `python -B ledger.py` emits JSON and deliberately exits 1 with global `passed: false`, even if its bounded check passes; arguments are rejected.
