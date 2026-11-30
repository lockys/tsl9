# 0xB664 / 0x9792 — status predicate + param-table wrapper

Reconstruction of two small helpers (image offsets `0x0B664..0x0B678`, `0x09792..0x0979C`).

## Behavior

- **`0xB664()`** — `return (([0x2000C233] & 0x60) == 0x40);`: true when bit 6 is set and bit 5 is clear
  in the status byte at `0x2000C233`. This is the "awaited condition" the retry callback `0x181A0`
  polls.
- **`0x9792(flag)`** — `return 0x9454(flag != 0 ? 250 : 2);`: tail-calls the parameter-table allocator
  `0x9454` (`v4160-09454-*`) with a count of 250 (large table) or 2 (small table) depending on `flag`.

## Verification

- `test.py` drives the real instructions for both in `rv.py` (for `0x9792`, with `0x9454` as a
  boundary), over 20,000 iterations. For `0xB664` it randomizes the status byte and asserts the
  `(x & 0x60) == 0x40` result; for `0x9792` it asserts the tail `0x9454` argument is `250` when `flag`
  is non-zero and `2` otherwise. All pass.

Offline static analysis only; no hardware was accessed.
