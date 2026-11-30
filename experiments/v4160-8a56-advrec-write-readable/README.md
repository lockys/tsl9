# 0x8A56 — advertising / scan-response record writer

Reconstruction of the original v4.1.60 function at image offset `0x8A56..0x8B6C`. Given a record
key, it selects the advertising (channel 0) or scan-response (channel 1) buffer, serializes a framed
record into it, and notifies the link layer via provider `+80`. This is the emitter that `0x82D2`
(and other builders) call.

## Behavior

`0x8A56(key, tag_byte, reclen, src)`:

1. If `reclen > 1039`, return (record too large).
2. Select the channel:
   - if `gp[150]` (adv key) `== key` and `key != 0xFFFE` and `accept_316(key, gp+128) == 1` → channel 0;
   - else if `gp[154]` (scan-rsp key) `== key` and `key != 0xFFFE` and `accept_316(...) == 1` → channel 1;
   - else return (no matching channel).
3. Buffers at `BASE = 0x2000B18C`, stride 1062. Framed record at `d = BASE + channel*1062 + 6`:
   - `d[0..1] = 0x7F55` (frame tag), `d[2] = tag_byte`, `d[3] = reclen>>8`, `d[4] = reclen&0xFF`;
   - `d[5 + i] = src[i]` for `i` in `0..reclen-1`;
   - `d[5 + reclen] = checksum`, where
     `checksum = (reclen_lo + tag_byte + reclen_hi + Σ src[i]) & 0xFF`.
4. Header region at `p = BASE + channel*1062`: `p[2..3] = reclen + 6` (total length), `p[4..5] = 0`.
5. Tail-call provider `+80` with `(gp[148 + channel*4], 1)` to notify.

## Verification

- `test.py` drives the real instructions from `0x8A56` in `rv.py` over 12,000 iterations with
  **boundary injection**: the two `provider+316` accept queries and the tail `provider+80` notify are
  stops; `accept_316` return values are injected (0/1/2), and the ordered event list (`p316` calls
  with their args, final `p80` with its handle/flag) plus the full serialized buffer — every record
  byte, the checksum, and the header length/zero fields — are compared against an independent model.
  Inputs bias toward the selection boundaries (`key == 0xFFFE`, key matching neither / adv / scan-rsp,
  `reclen` around 1039/1040). All pass.

Offline static analysis only; no hardware was accessed.
