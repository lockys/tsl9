# v4.1.60 writer at 0xb364 — offline evidence

`writer_b364.py` pins the 76,800-byte `ID-2966-V4.1.60-decoded.bin` with SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Addresses are virtual addresses with BIN base `0x8000`. The decoded instruction range is **half-open** `[0xb340, 0xb372)`: the 16-bit return at `0xb370` is included, the instruction beginning at `0xb372` is not. `decode` validates fields and all operands directly without the identity check; `inspect` first enforces the full-image pin. Neither uses Python `assert` for validation.

| PC | validated semantic instruction |
|---|---|
| b340 | lbu a4,6(a0) |
| b344 | lbu a5,7(a0) |
| b348 | c.srli a4,6 |
| b34a | c.slli a5,2 |
| b34c | c.or a4,a5 |
| b34e | lbu a5,8(a0) |
| b352 | c.andi a5,1 |
| b354 | c.slli a5,10 |
| b356 | c.or a5,a4 |
| b358 | auipc a4,0x20001 |
| b35c | lhu a4,-1122(a4), effective address 0x2000bef6 |
| b360 | beq a4,a5,0xb370 |
| b364 | auipc a4,0x20001 |
| b368 | sh a5,-1134(a4), effective address 0x2000bef6 |
| b36c | jal x0,0x13c4e (tail jump, no link) |
| b370 | c.jr ra (ret) |

The calculation is `(byte6 >> 6) | (byte7 << 2) | ((byte8 & 1) << 10)` (0..2047). Equality returns; inequality writes the halfword before the tail jump. The model stops at either control transfer; it does not execute the target or infer its effects. Return goes to initial `ra & ~1`, and tail jump leaves initial `ra` unchanged. Both initial `a0` and `ra` must be unsigned 32-bit values; other registers start at zero because the slice overwrites all others it reads.

## Synthetic model contract and limits

Memory is a supplied byte-addressed dictionary of 0..255 integer bytes, copied before execution. All bytes read must exist. Accesses are ordered `a0+6`, `a0+7`, `a0+8`, then little-endian halfword at `0x2000bef6`, then optionally the little-endian halfword store. Each access appears once in the trace with address, width and value. Address arithmetic wraps modulo 2^32, including each byte of a multi-byte access. Alias is permitted: a single shared byte map determines both input and old value; reads precede any store. No asynchronous modification occurs. Model assumes successful, exception-free accesses and valid instruction execution; missing bytes raise a host `KeyError`, not a simulated hardware fault. The destination is aligned, but source/device mapping, permissions, MMIO side effects, interrupts, alignment/fault behavior, timing, actual reset state and real hardware execution are not established by this synthetic model. No device is contacted.

`run` executes decoded instruction tuples; `oracle` independently computes the formula and ordered effects without interpreting those tuples. The tests compare full trace, resulting memory, exit PC and preserved ra, including aliases and RV32 address wrap. They enumerate all 256 byte7 values with seven byte6/byte8 combinations and equal/different old halfwords. Every bit of every instruction is individually mutated in memory, re-pinning only the image hash, and must be rejected by the field decoder, covering branch condition/registers/target and JAL destination/target as well as compressed instructions. This is finite synthetic evidence, not exhaustive hardware verification.

Run from this directory without creating bytecode files:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest test_writer_b364
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest test_writer_b364
```
