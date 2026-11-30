# 0x9E84 / 0x9E5C / 0x9EA6 / 0x9EE0 — device-config persistence cluster

Reconstruction of the device-config persistence cluster. The config block is an 8-byte record in
flash at `0x8077B00`.

## Behavior

- **`0x9E84(&word0, &word1)`** — read the 8-byte config; return its first two words.
- **`0x9E5C(src)`** — copy 8 bytes from `src` into a page buffer, then write it to flash `0x8077B00`
  via the flash write sequence `0x9C0A`.
- **`0x9EA6(val)`** — ensure the config byte at offset 4 (low byte of word1) equals `val`; if not,
  overwrite it and write the block back, retrying up to 5 times with read-back verification. Returns
  0 on success, 1 if still mismatched after 5 attempts.
- **`0x9EE0()`** — `0x9EA6(1)`, then tail-call `0x99E8(0)`.

## Verification

- `test.py` drives the real instructions in `rv.py` (26,000 total cases):
  - `0x9E84` — 8,000 iterations; provider `+76` copy performed in-harness from the seeded config;
    asserts the two returned words.
  - `0x9E5C` — 8,000 iterations; provider `+76` copy and `0x9C0A` as stops; asserts the page copy
    and that `0x9C0A` is called with `(0x8077B00, &8-bytes-from-src)`.
  - `0x9EA6` — 8,000 iterations with `0x9E84`/`0x9E5C` modelled as config read/write boundaries over
    a shared state, with the flash write made effective (70%) or a no-op; asserts the 0/1 result and
    the final config byte.
  - `0x9EE0` — 2,000 iterations; asserts it drives the config byte toward 1 and reaches the tail
    `0x99E8(0)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
