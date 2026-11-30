# 0x8202 / 0x820C / 0x821E — state-query / slot cluster

Reconstruction of three small helpers at image offsets `0x8202`, `0x820C`, `0x821E`, around the
connection state and the `gp[192..]` slot array (slots 0..2, each a per-slot byte at `gp[193 + idx]`).

## Behavior

- **`0x8202()`** — return the global state byte `(uint8)[0x2000BEE1]`.
- **`0x820C(idx)`** — if `idx <= 2`, clear the slot byte `gp[193 + idx] = 0` (else no-op).
- **`0x821E(idx)`** — slot readiness check: let `conn = *(void**)(gp+84)`; if `conn[4] & 8` return 0;
  if `idx > 2` return 0; otherwise return `gp[193 + idx] < 3 ? 1 : 0`.

## Verification

- `test.py` drives the real instructions for all three in `rv.py`:
  - `0x8202` — 5,000 iterations, random state byte, asserts the returned value.
  - `0x820C` — 5,000 iterations over `idx` 0..7 with all six slot bytes seeded non-zero; asserts only
    `gp[193+idx]` is cleared (and only when `idx <= 2`), all others untouched.
  - `0x821E` — 10,000 iterations randomizing `idx` (0..7), the `conn[4]` flags, and the slot byte;
    asserts the 0/1 result against the model (flag bit3, index bound, and `< 3` threshold).
  - All 20,000 pass.

Offline static analysis only; no hardware was accessed.
