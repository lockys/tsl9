# v4.1.60 tag entry: bounded offline model

`entry.c` is a readable callback-based host model of the instruction window `[0x16b7c, 0x16b8c)`, not a firmware replacement. The BIN is read only and checked against SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, base `0x8000`. The decoder checks the actual instruction bytes and operands, then independently interprets them. The result is a 32-bit modular read address `a0+11`, one byte read, `a4=1`, `a5=(tag-1)&255`, and PC `0x16c6c` if `a5>1`, otherwise `0x16b8c`.

The comparison covers all 32 registers (x0 fixed to zero), the final PC, and the address, width and value of the one read. The callback is synchronous, successful, and does not mutate the state. Synthetic address wrap and numeric aliases with instruction/branch addresses are stress cases in a separate synthetic memory mapping, not claims about executable memory or device mapping. Faults, MMIO, interrupts, intermediate register observation, ABI/calling convention, subsequent instructions, the full CPU, and device behavior are outside scope.

Run on Windows with the existing VS 2022 Build Tools and Python:

```
python -B experiments/v4160-tag-16b7c-entry-next/test.py
python -B -O experiments/v4160-tag-16b7c-entry-next/test.py
```

Both runs compile and execute C11 and C++17 models and three separately compiled negative controls. Each tests 256 tags at seven base addresses (1,792 cases per model). Offset and value controls each differ in 1,792 cases; the incorrect inclusive branch differs in 7. A legal in-memory mutation of the original LBU offset is decoded and differs from both compiled models in 1,792 cases; no BIN is modified. Truncated and unsupported instructions are rejected. Explicit checks remain active under Python `-O`. Current runs build in an isolated temporary directory and unload DLLs before cleanup. `vcvars64.bat` printed a missing `vswhere.exe` warning on this host, but all five builds and executions succeeded.
