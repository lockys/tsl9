# V4.1.60 0x8a56 taken branch and return: static evidence

The full pinned decoded BIN is mapped at 0x8000. Assuming 0x8a56 is an instruction boundary, its actual bytes decode as:

| PC | bytes | semantics |
|---|---|---|
| 0x8a56 | `9307f040` | `addi x15,x0,1039` |
| 0x8a5a | `63e9d710` | `bltu x15,x13,+274` → 0x8b6c when unsigned x13 > 1039 |
| 0x8b6c | `8280` | `c.jr x1`: transfer to `x1 & 0xfffffffe` |

If the branch is taken, its target is an instruction boundary for that transfer. The bytes alone do **not** independently establish that 0x8b6c is an original function entry or its extent. No claim is made about branch reachability, caller provenance, x1 validity, executable mapping, exceptions, or an actual return. The examples 0→0, 1→0 and 0xffffffff→0xfffffffe are only 32-bit address-bit arithmetic, not target simulation.

The separately pinned formal source `src/native/receive/transport_frame.c` defines `tsl9_filter_external_8a56`: it binds limit 1039 to a5, issues `bltu a5,a3,.Ltransport_large` with `R_RISCV_BRANCH` relocation to `tsl9_transport_bare_return_8b6c`, then uses `__builtin_unreachable()`. The exact named target definition is a separate `FRAME` function containing inline `ret`. This is the source-level symbol mapping, not proof that a compiler emits the BIN instruction sequence or that the symbol is linked at 0x8b6c. Both exact complete function definitions are checked; source and BIN are not conflated.

`probe.py` independently reads the entire BIN and source before and after, including on validation/argument/read errors, checks full SHA-256 pins and byte-for-byte drift, rejects unsupported encodings and arguments, and suppresses evidence on failure. CLI `passed` is always false and exit status always 1, even when `static_checks_passed` is true. No compiler, hardware, target execution or old/source changes are involved.

Tests flip every bit of each actual instruction and verify changed decoded semantics or rejection plus validation failure, with explicit operand/target checks, snapshot error paths and CLI behavior. Run with indexed Python:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a56-taken-return-turn45 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a56-taken-return-turn45 -v
```
