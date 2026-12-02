# 0x8a7a fallthrough, static only

The pinned v4.1.60 decoded BIN maps file offset zero to PC 0x8000. The actual referring instruction is `bne` at 0x8a76, not a previous caller. On its equality fallthrough, sequential decoding ends at the first control transfer:

| PC | raw little-endian | decoded fields | semantics |
|---|---|---|---|
| 0x8a76 | 6310a702 | bne x14,x10,+32 | unequal → 0x8a96; equal → 0x8a7a |
| 0x8a7a | c167 | c.lui x15,16 | x15 = 0x10000 |
| 0x8a7c | f917 | c.addi x15,-2 | x15 = (x15 - 2) modulo 2^32 |
| 0x8a7e | 630cf700 | beq x14,x15,+24 | equal → 0x8a96, otherwise → 0x8a82 |

No values are assumed for external inputs, no reachability is claimed, and no instruction beyond the first fallthrough transfer is decoded. The actual target source correspondence is **unknown**; the pinned source is contextual only and is not identified with the target or an earlier caller.

`probe.py` reads and compares complete source and BIN pre/post snapshots, including errors and unsupported arguments. It fails closed on unsupported encodings. Its global `passed` is always false and CLI exit status always 1; `static_checks_passed` only covers this bounded static check. No compiler, target execution, simulation, or hardware is used. Tests independently specify semantic effects of single-bit register and immediate mutations, including invalid compressed encodings.

Run tests with indexed Python, both normally and with `-O`:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a7a-fallthrough-turn47 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a7a-fallthrough-turn47 -v
```
