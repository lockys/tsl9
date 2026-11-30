# 0x188E2 — peripheral reset-pulse generator

Reconstruction of the original v4.1.60 function at image offset `0x188E2..0x1892C`.

## Behavior

Given a peripheral base address, it pulses (set then immediately clear) a reset bit at `0x4002100C`
— via the conditional-bit helper `0x19160` (reconstructed in `v4160-19142-*`) — selecting the bit
by which peripheral is named:

| `base` | Pulse |
|--------|-------|
| `0x40012400` | `0x19160(512, 1)` then `0x19160(512, 0)` → bit `0x200` |
| `0x40012800` | `0x19160(1024, 1)` then `0x19160(1024, 0)` → bit `0x400` |
| anything else | no-op |

The release call is a tail call (`j 0x19160`). This is the reset step used by the save/reconfigure
routine `0x197F0` (which calls `0x188E2(0x40012400)` around its reconfigure).

## Verification

- `test.py` drives the real instructions from `0x188E2` in `rv.py`, with `0x19160` as a boundary.
  It checks both special bases exhaustively and 20,000 random bases (weighted to include the special
  values and nearby addresses), asserting the ordered `(mask, flag)` call list matches the model
  (`[(bit,1),(bit,0)]` for the two known peripherals, empty otherwise). All pass.

Offline static analysis only; no hardware was accessed.
