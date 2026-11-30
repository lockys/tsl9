# 0x13E0E — 2-slot key manager (descriptor table at 0x2000C794)

Reconstruction of the original v4.1.60 function at image offset `0x13E0E..0x13E96`. It maintains the
two key slots of the descriptor table at `0x2000C794` — the same table that `0x82D2` scans and that
`0x8B90` clears on stop. Each slot is `{ uint16 key@2, uint8 flag@4, uint8 pad@5 }` at stride 4
(slot 0 at `base`, slot 1 at `base+4`, so the keys are at `base+2` and `base+6`). `0xFFFE` marks a
free slot. The routine is self-contained (no sub-calls).

## Behavior

`0x13E0E(key, mode)`:

- **mode 2 (add)** — store `key` into the first free slot (`key@slot = key`, `flag = 0`, `pad = 0`);
  if neither slot is free, no-op.
- **mode 1 (mark)** — find the slot whose key equals `key`, set its `flag = 1` (`pad = 0`); no match
  → no-op.
- **else (remove; any `mode ∉ {1,2}`)** — find the slot whose key equals `key`, set its key to
  `0xFFFE` (`flag = 0`, `pad = 0`); no match → no-op.

In all cases slot 0 is examined before slot 1.

## Verification

- `test.py` drives the real instructions from `0x13E0E` in `rv.py` over 40,000 iterations against an
  independent model, randomizing `key` and both slots' key (drawn from a pool including `0xFFFE`),
  flag, and pad bytes, across all four `mode` values 0..3. It asserts the full 6-field post-state
  (both slots' key/flag/pad) matches the model. All pass.

Offline static analysis only; no hardware was accessed.
