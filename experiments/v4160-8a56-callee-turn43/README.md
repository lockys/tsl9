# 0x8a56 entry: bounded static evidence

The pinned V4.1.60 BIN is mapped at 0x8000. The pinned source marker includes the **exact** original instruction at 0x14738 and its relocation, not just an earlier block label. Assuming 0x14738 is an instruction boundary and reached, the bytes `ef40efb1` decode as `jal x1, -48354` to 0x8a56, link 0x1473c. This does not establish reachability or actual return.

Assuming 0x8a56 is an instruction boundary, decode sequentially only through its first control transfer:

| PC | raw bytes (little endian) | exact fields | conditional instruction meaning |
|---|---|---|---|
| 0x8a56 | `9307f040` | `addi x15, x0, 1039` | x15 receives 1039 |
| 0x8a5a | `63e9d710` | `bltu x15, x13, +274` | taken if unsigned x15 < x13; target 0x8b6c, fallthrough 0x8a5e |

Earlier reports identifying this branch as BGEU are stale and wrong: funct3 6 is BLTU; funct3 7 is BGEU. Historical receipts and runs are not corrected retroactively.

Neither instruction encodes a memory operand. Both branch paths and instruction boundaries are conditional; no later instruction is decoded. Entry values including x10 and other call parameters are unknown: the caller's frame and prior control flow are not established here. This is not a callee-wide return, side-effect, pointer-validity, reachability or execution claim. No target execution, simulation, compiler or hardware is used.

`probe.py` reads the actual BIN and source and verifies complete SHA-256 pins before and after, including failure paths; it rejects unsupported instructions and mismatching literal fields. CLI output always has global `passed: false` and exits 1, even for successful static checks; all arguments are rejected. Tests cover precise operand bit mutations, guards, source instruction marker, error-path post hashes and CLI. Run with the indexed interpreter:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a56-callee-turn43 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a56-callee-turn43 -v
```
