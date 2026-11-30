# 0x93AA / 0x93EE — config apply + reset

Reconstruction of two helpers (image offsets `0x093AA..0x093EC`, `0x093EE..0x0940E`) that drive the
config MMIO peripheral at `0x40000400`. They are the tail / cleanup targets of the config allocators
`0x09410` / `0x09454` / `0x09508`.

## Behavior

- **`0x93AA()`** — apply a pending reconfigure. If `((*(gp+84))[2] | [0x2000BEC0]) != 0` (a change is
  pending), clear three bookkeeping globals (`0x2000BEC2`/`0x2000BEC1`/`0x2000BEBC`) and the counter
  register `0x40000424`, then set bit 0 of the control register `0x40000400` (the "apply" strobe).
  Otherwise it does nothing.
- **`0x93EE()`** — reset the peripheral: `0x4000042C = 0xFFFF`, `0x4000043C = 0`, and clear bit 0 of
  `0x40000400`.

Together they bracket a config update: the allocator calls `0x93EE` to quiesce the peripheral before
freeing/reallocating, and `0x93AA` raises the apply strobe once the new config is staged.

## Verification

- `test.py` drives the real instructions for both in `rv.py` (pure MMIO, no boundaries). For `0x93AA`
  (20,000 iterations over random `(*(gp+84))[2]`, `[0x2000BEC0]`, and control value) it asserts that the
  globals/`0x40000424` are cleared and `0x40000400` bit 0 set **iff** the pending condition holds (and
  left untouched otherwise). For `0x93EE` it asserts the three register writes. All pass.

Offline static analysis only; no hardware was accessed.
