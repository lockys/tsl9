# 0x12E8A — service descriptor init

Reconstruction of the original v4.1.60 function at image offset `0x12E8A..0x12EE2`.

## Behavior

```
provider+72(0x2000C494, 0, 256);     // zero a 256-byte descriptor block
*(uint32*)(0x2000C494+0)  = 0xB431402;
*(uint32*)(0x2000C494+4)  = 0xD450C44;
*(uint32*)(0x2000C494+8)  = 0x2B0C2C0A;
*(uint32*)(0x2000C494+12) = 0x5F1F501E;
*(uint32*)(0x2000C494+16) = 0x2A211E20;
[0x2000C494+255] = 0x5A;              // validity marker (90)
0x12E54();                           // register (tail)
```

It zeroes the service-descriptor block at RAM `0x2000C494` (one of the firmware's preset blocks),
stamps a fixed 5-word descriptor (a 128-bit+ UUID/characteristic value) plus the `0x5A` validity
marker at offset 255, then hands off to `0x12E54` to register the service. The marker `0x5A = 90`
matches the validity byte checked by `0x1824C`.

## Verification

- `test.py` drives the real instructions from `0x12E8A` in `rv.py`, with `provider+72` (emulated as a
  fill) and `0x12E54` as boundaries. The function takes no inputs, so a single run is exhaustive. It
  asserts the `provider+72(0x2000C494, 0, 256)` zero, the exact five descriptor words, the `0x5A`
  marker at offset 255, and the tail `0x12E54()`. Passes.

Offline static analysis only; no hardware was accessed.
