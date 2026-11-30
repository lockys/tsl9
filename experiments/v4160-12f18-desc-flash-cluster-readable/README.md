# 0x12F18 / 0x12EE6 / 0x12F48 — descriptor init + flash commit

Reconstruction of three related helpers (image offsets `0x12F18`, `0x12EE6`, `0x12F48`), companions to
the service-descriptor init `0x12E8A`.

## Behavior

- **`0x12F18()`** — `provider+72(0x2000C30C, 0, 256); [0x2000C30C+255] = 0x5A; tail 0x12EE6();`:
  zero the `0x2000C30C` preset block, stamp the validity marker, then hand off to the flash writer.
- **`0x12EE6()`** — `provider+76(buf, 0x2000C30C, 256); 0x9C0A(0x8077800, buf);`: copy the preset
  block to a local buffer and commit it to the flash/XIP region at `0x8077800`.
- **`0x12F48()`** — `provider+76(buf, 0x2000C594, 256); 0x9C0A(0x8077700, buf);`: the same for the
  `0x2000C594` preset block, committed to `0x8077700`.

`0x9C0A` writes a 256-byte block to a `0x8077xxx` target (flash/NVM); the preset blocks at
`0x2000C30C`/`0x2000C594` are the firmware's staged service/characteristic descriptors.

## Verification

- `test.py` drives the real instructions for all three in `rv.py`, with `provider+72`/`provider+76`,
  `0x9C0A`, and `0x12EE6` as boundaries (fill/copy emulated). The functions take no inputs, so single
  runs are exhaustive. It asserts: `0x12F18`'s zero of `0x2000C30C`, the `0x5A` marker at +255, and the
  tail `0x12EE6`; and each flash writer's `provider+76(buf, src, 256)` copy source and
  `0x9C0A(dest, buf)` commit target. All pass.

Offline static analysis only; no hardware was accessed.
