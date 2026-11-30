# 0x9F4C / 0x9F74 / 0x9F7A — watchdog init + flag helpers

Reconstruction of three functions, including the independent-watchdog initializer confirming the
`0x40003000` peripheral the main super-loop (`0x8180`) refreshes with `0xAAAA`.

## Behavior

- **`0x9F4C()`** — IWDG-style watchdog init at `0x40003000` (KR=+0, PR=+4, RLR=+8):
  `KR = 0x5555` (enable PR/RLR access); `PR = 3`; `RLR = 1500`; `KR = 0xAAAA` (reload);
  `KR = 0xCCCC` (start). These are the classic STM32 IWDG key values, and the super-loop's
  per-pass `0xAAAA` write to `[0x40003000]` is the watchdog refresh.
- **`0x9F74()`** — `gp[175] = 0`.
- **`0x9F7A()`** — set the connection-mode flag `gp[172]`: `conn = *(void**)(gp+84)`;
  if `(conn[8] & 16) == 0` set `gp[172] = 0`; else `s = status_8202()` and
  `gp[172] = (s != 0) ? ((gp[354] ^ 1) & 1) : 0`.

## Verification

- `0x9F4C` — run once in `rv.py`; asserts the final `[0x40003000] == 0xCCCC` (last key), `[+4] == 3`,
  `[+8] == 1500`. The three ordered `KR` key writes are a deterministic constant stream from the
  instruction sequence (only the last persists in a pure-memory model); documented structurally.
- `0x9F74` — run once; asserts `gp[175]` cleared.
- `0x9F7A` — 20,000 iterations with `0x8202` as a boundary (injected status); random `conn[8]`,
  status, and `gp[354]`; asserts `gp[172]` against the model.
- All pass.

Offline static analysis only; no hardware was accessed.
