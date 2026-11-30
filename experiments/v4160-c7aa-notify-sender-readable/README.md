# 0xC7AA — notification sender

Reconstruction of the original v4.1.60 function at image offset `0xC7AA..0xC7E8`. It latches a
notification state byte at `0x2000BF26`; when that is cleared (`a0 == 0`) it runs a pending handler
(`0xFAF8`) and, if the connection permits (`conn[1] & 4`), copies slot 8 into a buffer and sends it
(`0x12A08`) when the slot carries a payload (`buf[2] != 0`). `conn = *(uint8_t**)(gp+84)`.

## Behavior

`0xC7AA(a0)`:

- `[0x2000BF26] = a0`;
- if `a0 != 0` return;
- `sub_faf8()`;
- if `(conn[1] & 4) == 0` return;
- `slot_copy_82a8(1, 8, buf)`;
- if `buf[2] != 0` `send_12a08(buf)`.

## Verification

- `test.py` drives the real instructions from `0xC7AA` in `rv.py` over 30,000 iterations with
  `0xFAF8`, `0x82A8` (fills the buffer with slot 8), and `0x12A08` as boundaries. For random `a0`,
  `conn[1]`, and slot bytes (30% force `slot[2]=0`), it asserts the latched `[0x2000BF26]`, the
  ordered event list (`faf8` / `copy` / optional `send`), and the sent buffer. All pass.

Offline static analysis only; no hardware was accessed.
