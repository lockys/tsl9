# 0x8a76 conditional successors: offline decode

The full pinned v4.1.60 BIN is mapped at 0x8000. These are manually specified expected instruction records checked against independently decoded BIN bytes, not execution results:

| Boundary | PC | bytes | decoded instruction |
|---|---:|---|---|
| branch | 0x8a76 | 6310a702 | bne x14,x10,+32 → 0x8a96 |
| if x14 equals x10, fallthrough | 0x8a7a | c167 | c.lui x15,16 (upper immediate, 0x10000) |
| if x14 differs from x10, taken | 0x8a96 | 83d7a109 | lhu x15,154(x3) |

Only the first instruction at each conditional successor is decoded. No reachability, runtime register values, GP or stack effects are established. The actual source correspondence for this target is unknown: the pinned `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` is context, not the target source; a caller marker is not a target marker. No execution, C simulation, compiler or hardware is used.

Both complete BIN and source are independently hashed before and after, including failure paths; any error suppresses evidence. The CLI accepts no arguments, always reports global `passed: false`, and exits 1, even when bounded static checks pass. Tests mutate every branch bit including signed offset and opcode/funct3 distinctions, and run normally and optimized:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a76-branch-successors-turn46 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a76-branch-successors-turn46 -v
```
