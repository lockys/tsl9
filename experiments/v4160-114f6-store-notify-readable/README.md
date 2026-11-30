# 0x114F6 / 0x1152C — store parameters + notify

Reconstruction of two helpers (image offsets `0x114F6..0x1152A`, `0x1152C..0x11542`).

## Behavior

- **`0x114F6(_, a1, a2)`** — store the two parameters into globals, run `0x11356()`, then notify:
  ```
  [0x2000BFD0].halfword = a1;
  [0x2000BFD2].byte     = a2;
  0x11356();
  provider+88([0x2000BFC8], 2, 480);   // tail
  ```
- **`0x1152C()`** — the bare notify: `provider+88([0x2000BFC8], 2, 480)` with no store and no
  `0x11356` call.

Both notify the provider through slot +88 with the connection id at `[0x2000BFC8]`, a selector `2`, and
a value `480`. `0x114F6` first records a halfword and a byte parameter and runs an intermediate
`0x11356`.

## Verification

- `test.py` drives the real instructions in `rv.py`, with `0x11356` and provider `+88` as boundaries,
  over 20,000 iterations randomizing `a1`, `a2`, and the id byte. For `0x114F6` it asserts the
  `[0x2000BFD0]`/`[0x2000BFD2]` stores, the `0x11356()` call, and the tail
  `provider+88([0x2000BFC8], 2, 480)`. For `0x1152C` it asserts the same bare tail notify. All pass.

Offline static analysis only; no hardware was accessed.
