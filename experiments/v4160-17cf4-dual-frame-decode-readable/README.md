# 0x17CF4 — dual sensor-frame decoder

Reconstruction of the original v4.1.60 function at image offset `0x17CF4..0x17F7A` (~130 instructions).

## Behavior

Decodes two 16-byte sensor frames and debounces four packed fields of each against stored thresholds,
OR-accumulating a change-detect status word, then sends it and re-arms itself.

- Each frame is fetched with `0x82A8(1, cmd, &frame)` — frame 1 uses `cmd = 16`, frame 2 `cmd = 17`.
  Each read is gated by a flag byte (`[0x2000C932]` for frame 1, `[0x2000C944]` for frame 2).
- The four fields of a frame are packed into words `w0/w1/w2` (= frame bytes `[0:4]/[4:8]/[8:12]`):
  ```
  f0 = ((w1 & 0x7F) << 5) | (w0 >> 27);   // 12-bit
  f1 = (w1 >> 8) & 0xFFF;
  f2 = w1 >> 20;
  f3 = w2 & 0xFFF;
  ```
- Each field runs through the hysteresis comparator `0x17CB2` (`v4160-17cb2-*`) against a per-field
  stored threshold/flag, with a per-field `(mask_hi, mask_lo)` pair OR-ed into the shared status word
  on a crossing. The eight mask pairs are the firmware constants
  `{(4,8),(128,64),(0x4000,0x8000),(1024,0x800)}` (frame 1) and
  `{(1,2),(32,16),(0x1000,0x2000),(256,512)}` (frame 2).
- Finally `0x17C4E()` sends the resulting status, and — if two guard flags are clear —
  `0x90B0(&0x17CF4)` re-arms this decoder (self pointer `auipc 0x17F6A − 630`).

## Verification

- `test.py` drives the real instructions from `0x17CF4` in `rv.py`, with `0x82A8`/`0x17CB2`/`0x17C4E`/
  `0x90B0` as boundaries (both frame gates preset so both blocks run), over 5,000 iterations with two
  fully-randomized 16-byte frames. On each `0x82A8` it injects the controlled frame; it then asserts
  the exact ordered boundary sequence `[82a8(16), cb2×4, 82a8(17), cb2×4, 17c4e, 90b0(0x17CF4)]` and,
  for every comparator call, the `(mask_hi, mask_lo)` constants and the extracted 12-bit field value
  (`a6`) computed from the injected frame. All pass. (The comparator's own flag/threshold/status
  effects are verified separately in `v4160-17cb2-*`.)

Offline static analysis only; no hardware was accessed.
