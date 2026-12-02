# 0x8a7a bounded candidate

Independent bit-field decoding of the pinned v4.1.60 BIN (flash base 0x8000), following the earlier `v4160-8a7a-fallthrough-turn47` ledger:

| PC | bytes | fields | effect |
|---|---|---|---|
| 8a7a | c1 67 | compressed LUI, rd=15, signed imm=16 | x15 = 0x10000 |
| 8a7c | f9 17 | compressed ADDI, rd=15, signed imm=-2 | x15 = 0x0000fffe |
| 8a7e | 63 0c f7 00 | BEQ x14,x15,+24 | first control; not included in candidate |

The prefix has no inputs and changes only x15. `candidate.c` returns that register explicitly; no earlier GP read is reinterpreted or assumed. Arrival at the prefix, source correspondence, and behavior beyond it remain unknown. The separately pinned source is contextual, not claimed to match the image. The C expression uses `uintmax_t` before shifts and subtraction, and requires 8-bit bytes; no target executable is used.

`check.py` pins the entire actual BIN, contextual source and candidate, independently re-reads all three after success or failure, rejects all arguments, and tests each window bit. Independently of the candidate pin, a strict C subset checker accepts only the fixed existing include/8-bit guard and explanatory comment preamble, followed by the single struct and function grammar; it checks the output register and constant operands explicitly. No other preprocessing, comments, aliases or extra constructs are accepted. Register and constant mutations must each produce their specific semantic rejection through that same checker. Candidate identity and grammar checks are not a proof of compilation or runtime behavior. Global `passed` is always false and the CLI always exits 1; `bounded_passed` denotes only these static checks. No compiler, target, hardware, or ISA emulator is invoked.

Tests (indexed Python):

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a7a-candidate-turn48 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a7a-candidate-turn48 -v
```
