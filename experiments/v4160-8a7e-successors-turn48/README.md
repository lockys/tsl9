# 0x8a7e branch successors — static evidence

Input: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, 76800 bytes, file offset 0 corresponds to PC 0x8000.

At 0x8a7e, raw little-endian `630cf700` is RV32 `beq x14,x15,+24`: target 0x8a96 if equal, fallthrough 0x8a82 otherwise. The immediate is relative to the branch PC, not the fallthrough. First raw instructions at the two possible successors:

| edge | PC | bytes | length |
|---|---:|---|---:|
| taken | 0x8a96 | `83d7a109` | 4 |
| fallthrough | 0x8a82 | `b7070400` | 4 |

These are static alternatives, not a claim that the branch or either successor is reached, nor any assumption about register values or flags. No source correspondence is established. Successor semantics are deliberately not inferred.

`probe.py` checks the entire pinned BIN before and after analysis, including validation failures and unsupported arguments. `passed` is always false and CLI exit is always 1; `static_checks_passed` means only the bounded checks succeeded. No target/ISA execution, compiler, or hardware is used. Tests independently specify fixed records and bit-level branch semantics, opcode and bounds failures, input snapshots, and CLI behavior.

Run from the repository root with the indexed Python:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a7e-successors-turn48 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a7e-successors-turn48 -v
```
