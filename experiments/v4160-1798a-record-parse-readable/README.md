# 0x1798A — record parse / notify dispatcher

Reconstruction of the original v4.1.60 function at image offset `0x1798A..0x179F8` (guard at `0x1798A`,
prologue at `0x17992`). It is the tail-call target of `0x17BC4` and others.

## Behavior

Given `(mode, idx)`:

- **`idx > 35`** → return (index out of range).
- **`mode != 0`** (notify path) → `gp[376] = (byte)idx`; `provider+88(gp[379], 2, 2)`; return.
- **`mode == 0`** (parse path):
  - copy a 7-byte record from `gp[100] + idx*7` into a local buffer via `provider+76`;
  - `field = (record.word[0] >> 10) & 63`;
  - if `field & 1` → `gp[367] = (record.word[1] >> 23) & 1`;
  - if `field & 2` → `gp[368] = (record.word[1] >> 23) & 1`;
  - `0x1787C(&record)`.

So it either records the index and pings the provider (mode set), or reads one 7-byte table record,
decodes a 6-bit field plus a single status bit into `gp[367]`/`gp[368]`, and forwards the record to
`0x1787C`.

## Verification

- `test.py` drives the real instructions from `0x1798A` in `rv.py`, with provider `+76`/`+88` and
  `0x1787C` as boundaries (`+76` emulated to write a controlled 7/8-byte record), over 20,000
  iterations randomizing `mode`, `idx` (hitting both `<=35` and `>35`), the two record words, the
  `gp[100]` table base, and `gp[379]`. It asserts: the out-of-range return; the notify path
  (`gp[376]`, `provider+88(gp[379],2,2)`); and the parse path (the `provider+76(buf, gp[100]+idx*7, 7)`
  source address, the conditional `gp[367]`/`gp[368]` writes keyed by the decoded field bits, and the
  `0x1787C` forward). All pass.

Offline static analysis only; no hardware was accessed.
