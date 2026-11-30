# 0x18F56 — read 6-byte device identifier

Reconstruction of the original v4.1.60 function at image offset `0x18F56..0x18F86`. It reads a
6-byte (48-bit) unique identifier from the chip's factory information region and copies it,
little-endian, into the caller's buffer. The firmware uses these six bytes as the device address.

## Behavior

`0x18F56(out)`:

- `w = [0x1FFFF7E8]` — first word of the factory id; store `out[0..3]` little-endian.
- `w = [0x1FFFF7EC]` — next word; store its low two bytes as `out[4..5]` little-endian.

The high two bytes of the second word are ignored; only six bytes are written.

## Verification

- `test.py` drives the real instructions from `0x18F56` in `rv.py` over 20,000 iterations,
  randomizing the two factory words. It asserts the six output bytes equal the little-endian
  low-4 / low-2 split of `[0x1FFFF7E8]` / `[0x1FFFF7EC]`, and that `out[6]` is left untouched.
  All pass.

Offline static analysis only; no hardware was accessed.
