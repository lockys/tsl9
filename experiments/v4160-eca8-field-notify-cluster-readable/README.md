# 0xECA8 / 0xED00 — field-notify setter + buffer checksum

Reconstruction of two reusable leaves. `0xECA8` is called repeatedly by the frame decoder `0xB730`
to unpack 2-state bit-fields and notify on change; `0xED00` is the length-prefixed byte-sum checksum
used by the packet builder `0xA054`.

## Behavior

- **`0xECA8(slot, val, code_a, code_b, a, b)`** — set a 2-state field and notify on change:
  - if `val != a && val != b` return 0 (val must be one of the two valid states);
  - `enabled = feature_enabled_828c()`; if not enabled, `*slot = val` and return 0 (store, no notify);
  - if `*slot == val` return 0 (unchanged);
  - else `*slot = val`; `dispatch_167a6(val == a ? code_a : code_b)`; return `enabled`.
- **`0xED00(buf, skip)`** — checksum: `sum = (buf[0] + buf[1]) & 0xFF`; for `i` in `0..buf[2]-1`, if
  `i != skip`, `sum = (sum + buf[3 + i]) & 0xFF`; return `sum`.

## Verification

- `test.py` drives the real instructions in `rv.py` (50,000 total cases):
  - `0xECA8` (30,000) — `0x828C` (enabled) and `0x167A6` (dispatch) as boundaries; `a`/`b`/`val`
    biased to `{1,2}` plus fuzz. Asserts the return value, whether/what `0x167A6` was dispatched, and
    the final `*slot` against the model.
  - `0xED00` (20,000) — random length-prefixed buffer and `skip` (biased to in-range / out-of-range);
    asserts the checksum. Runs natively (pure function).
  - All pass.

Offline static analysis only; no hardware was accessed.
