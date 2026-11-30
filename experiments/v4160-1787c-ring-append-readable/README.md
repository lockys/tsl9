# 0x1787C — ring-buffer record append

Reconstruction of the original v4.1.60 function at image offset `0x1787C..0x178F6`.

## Behavior

Appends a 7-byte record to a 16-slot ring buffer and arms the retry on the first record. The ring
control block is at RAM `0x2000C8AC`:

- `byte[1]` (`0x2000C8AD`) — write index (mod 16)
- `byte[2]` (`0x2000C8AE`) — count/state (also the decision byte, read once up front)
- records start at `byte[3]`, 7 bytes per slot

```
state = ctrl[2];
if (state <= 15) {
    idx = ctrl[1];
    provider+76(&ctrl[3 + 7*idx], record, 7);   // store the record
    ctrl[1] = (idx + 1) & 15;                    // advance write index
    ctrl[2] = state + 1;                         // bump count
}
if (state == 0) tail 0x17666(255);               // first record: arm the retry
else return;
```

Both the range check and the arm decision read the same byte `0x2000C8AE` (the `auipc`s at `0x17882`
and `0x1788C` both resolve there), captured before the increment — so the arm fires exactly when the
buffer was previously empty. `0x17666(255)` is the notify+arm routine reconstructed in
`v4160-17666-arm-retry-readable`.

## Verification

- `test.py` drives the real instructions from `0x1787C` in `rv.py`, with provider `+76` and `0x17666`
  as boundaries, over 20,000 iterations randomizing the record pointer, the state byte (hitting `0`,
  `1..15`, and `>15`), and the write index. It asserts the `provider+76(&ctrl[3+7*idx], record, 7)`
  store (and its computed destination), the `ctrl[1]`/`ctrl[2]` updates, and the `0x17666(255)` tail
  call exactly when `state == 0`. All pass.

Offline static analysis only; no hardware was accessed.
