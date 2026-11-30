# 0x12F7E — masked service-descriptor init

Reconstruction of the original v4.1.60 function at image offset `0x12F7E..0x1304E`.

## Behavior

Builds a 48-byte service descriptor at RAM `0x2000C594` and tail-calls the flash writer `0x12F48`:

```
provider+72(0x2000C594, 0, 256);     // zero a 256-byte descriptor block
for each word i: w[i] = (w[i] & mask_i) | const_i;   // read-modify-write
[0x2000C594+48]  = 0;
[0x2000C594+255] = 0x5A;              // validity marker
tail 0x12F48();                      // copy block and commit to flash (0x8077700)
```

Each word is a read-modify-write that preserves a few bits of the existing value and OR-s in a
constant. Because the block was just zeroed, every `(0 & mask) | const` reduces to the constant, so the
descriptor is a fixed 12-word pattern:

```
FF000000 99800300 0000FF04 049AA023 030000FF FF089B00
A0230000 00FF089C 9F000300 FF00FF0C 0C9E9803 03FF00FF
```

This is the longest of the service-descriptor builders (companion to `0x12E8A` / `0x12F18`); the RMW
form lets the same routine be reused on a non-zeroed block to update only selected bits.

## Verification

- `test.py` drives the real instructions from `0x12F7E` in `rv.py`, with `provider+72` (emulated as a
  fill) and `0x12F48` as boundaries. The function takes no inputs, so a single run is exhaustive. It
  asserts the `provider+72(0x2000C594, 0, 256)` zero, the exact 12 descriptor words, the `0` at +48 and
  `0x5A` marker at +255, and the tail `0x12F48()`. Passes.

Offline static analysis only; no hardware was accessed.
