# 0xD052 / 0xD05C — state getter + command-record setter

Reconstruction of two small helpers (image offsets `0x0D052..0x0D05A`, `0x0D05C..0x0D07A`).

## Behavior

- **`0xD052()`** — `return [0x2000BF44];`: reads a device state byte. `0x1040E` compares its result to
  `4`, so this is a connection/link state enum.
- **`0xD05C(a0, a1, a2)`** — writes a 4-byte command record at `0x2000BF38`:
  `{ 1, (uint8)a0, (uint8)(-a2), (uint8)a1 }`. The first byte (`1`) marks the record valid; `a2` is
  stored negated (a signed offset/delta).

## Verification

- `test.py` drives the real instructions for both in `rv.py` (pure, no boundaries), over 20,000
  iterations. For `0xD052` it asserts the returned state byte; for `0xD05C` it asserts the four record
  bytes (`1`, `a0`, `-a2`, `a1`) at `0x2000BF38`. All pass.

Offline static analysis only; no hardware was accessed.
