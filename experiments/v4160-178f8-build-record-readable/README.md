# 0x178F8 — build fixed record + append

Reconstruction of the original v4.1.60 function at image offset `0x178F8..0x17946` (entry `0x178F8`
loads provider slot +72; `0x178FE` is the prologue).

## Behavior

Builds a fixed 7-byte record and appends it to the ring buffer via `0x1787C`:

```
provider+72(buf, 0, 7);              # zero the 7-byte local buffer
buf.word[0] = (0 & 0x3FF) | 0xFF000C00;   # = 0xFF000C00
buf.half[4] = (0 & 0xE000) | 0x1F00;      # = 0x1F00
buf.byte[6] = 0 | 0x80;                   # = 0x80
0x1787C(&buf);
```

Because the mask-and-OR operations run over the freshly-zeroed buffer, the result is constant — the
record bytes are `{ 00, 0C, 00, FF, 00, 1F, 80 }`. This is the periodic status/keepalive record
producer scheduled and armed by `0x17BC4` (`v4160-17b98-retry-schedulers-readable`), which then feeds
the ring append reconstructed in `v4160-1787c-ring-append-readable`.

## Verification

- `test.py` drives the real instructions from `0x178F8` in `rv.py`, with provider `+72` (emulated as
  a fill so the buffer is deterministic) and `0x1787C` as boundaries. The function takes no inputs, so
  a single run is exhaustive. It asserts the `provider+72(buf, 0, 7)` zero, the exact 7 record bytes
  `[00, 0C, 00, FF, 00, 1F, 80]`, and the `0x1787C(&buf)` append. Passes.

Offline static analysis only; no hardware was accessed.
