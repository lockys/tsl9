# 0xEDF2 — notification packet build + send

Reconstruction of the original v4.1.60 function at image offset `0xEDF2..0xEE2E`. It builds and sends
a 12-byte notification packet: it copies slot 9 into a stack buffer, toggles a persistent 1-bit
sequence flag at `0x2000BF8C` and folds it into bit 2 of `buf[3]`, then sends the buffer via
`0x12A08`.

## Behavior

`0xEDF2()`:

- `slot_copy_82a8(1, 9, buf)` — `buf[0..11] = slot 9`;
- `[0x2000BF8C] ^= 1`; `seq = [0x2000BF8C] & 1` (toggle the persistent sequence bit);
- `buf[3] = (buf[3] & ~4) | (seq << 2)` (fold `seq` into bit 2);
- `send_12a08(buf)`.

## Verification

- `test.py` drives the real instructions from `0xEDF2` in `rv.py` over 20,000 iterations with
  `0x82A8` and `0x12A08` as boundaries. On the `0x82A8` hit it asserts the args `(1, 9, buf)` and
  fills the destination with 12 random slot bytes; at the `0x12A08` send it captures the 12-byte
  buffer. For random slot contents and `[0x2000BF8C]`, it asserts the sent buffer equals the slot
  with `buf[3]`'s bit 2 set to the toggled sequence bit, and that `[0x2000BF8C]` was toggled. All
  pass.

Offline static analysis only; no hardware was accessed.
