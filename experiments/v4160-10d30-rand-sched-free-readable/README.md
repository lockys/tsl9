# 0x10D30 / 0x10D60 — random-delay scheduler + cached-object free

Reconstruction of two helpers (image offsets `0x10D30..0x10D5E`, `0x10D60..0x10D98`).

## Behavior

- **`0x10D30(_, arg)`** — `r = provider+56();` then tail-call
  `provider+368(arg, 0, r % 1000000)`: schedule `arg` with a random delay drawn in `[0, 1000000)`
  from the entropy source (provider +56) via the scheduler slot (+368).
- **`0x10D60()`** — `ptr = [0x2000BFDC];` if non-null: `provider+380(ptr[32])` (notify with a 16-bit
  field of the object), `provider+104(ptr)` (free), then clear `[0x2000BFDC] = 0`. If null, return.

## Verification

- `test.py` drives the real instructions in `rv.py`, with the provider slots `+56`/`+368`/`+380`/
  `+104` as boundaries. For `0x10D30` (20,000 iterations over random `arg` and `provider+56` return)
  it asserts the `provider+56()` call and the tail `provider+368(arg, 0, r % 1000000)`. For `0x10D60`
  it asserts the null-pointer early return, and the `provider+380(ptr[32])` + `provider+104(ptr)` +
  cleared `[0x2000BFDC]` sequence when the cached pointer is non-null. All pass.

Offline static analysis only; no hardware was accessed.
