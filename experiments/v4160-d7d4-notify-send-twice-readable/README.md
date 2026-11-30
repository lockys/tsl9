# 0xD7D4 — slot-8 notification, sent twice

Reconstruction of the original v4.1.60 function at image offset `0xD7D4..0xD80E`. It builds a slot-8
notification packet, folds a status bit into `buf[3]` from the argument, and (when the slot carries a
payload) sends it twice via `0x12A08`.

## Behavior

`0xD7D4(flag)`:

- `slot_copy_82a8(1, 8, buf)`;
- if `buf[2] == 0` return;
- `buf[3] = buf[3] | ((flag == 0) ? 2 : 1)`;
- `send_12a08(buf)`; `send_12a08(buf)` (sent twice).

## Verification

- `test.py` drives the real instructions from `0xD7D4` in `rv.py` over 30,000 iterations with
  `0x82A8` (fills slot 8) and `0x12A08` as boundaries. For random `flag` and slot bytes (30% force
  `slot[2]=0`), it asserts no sends when `buf[2]==0`, else exactly two sends of the same buffer with
  `buf[3]` OR'd with `(flag==0)?2:1`. All pass.

Offline static analysis only; no hardware was accessed.
