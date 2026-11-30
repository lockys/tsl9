# 0xED36 — notification-enable handler (CCCD-style)

Reconstruction of the original v4.1.60 function at image offset `0xED36..0xEDA4`. It latches the
requested flag at `gp[264]`; on a 0↔1 transition (and only if the link permits, `conn[8] & 64`) it
records the state via `0xBD5A`, builds a 12-byte packet from slot 9 with the state folded into bit 2
of `buf[3]`, and sends it via `0x12A08` when the slot carries a payload (`buf[2] != 0`).
`conn = *(uint8_t**)(gp+84)`.

## Behavior

`0xED36(sub)`:

- if `(conn[8] & 64) == 0` return;
- if `gp[264] == sub` return (no change);
- if `(gp[264]==1 && sub==0) || (gp[264]==0 && sub==1)` (0↔1 transition):
  - `set_state_bd5a(sub != 0 ? 1 : 0)`;
  - `slot_copy_82a8(1, 9, buf)`;
  - `buf[3] = (buf[3] & ~4) | ((sub & 1) << 2)`;
  - if `buf[2] != 0`, `send_12a08(buf)`;
- `gp[264] = sub`.

## Verification

- `test.py` drives the real instructions from `0xED36` in `rv.py` over 40,000 iterations with
  `0xBD5A`, `0x82A8` (fills the buffer with 12 random slot bytes), and `0x12A08` as boundaries.
  Inputs fuzz `sub`, `conn[8]`, `gp[264]`, and the slot bytes (30% force `slot[2]=0` to exercise the
  no-send branch). Each case's ordered event list (`bd5a` / `copy` / `send` with the built buffer)
  and the final `gp[264]` are compared against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
