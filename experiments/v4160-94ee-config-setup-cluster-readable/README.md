# 0x94EE / 0x9508 — config field setter + parameter-table initializer

Reconstruction of a config-field setter (with a continuation tail-jump) and an allocate-and-fill
parameter-table initializer.

## Behavior

- **`0x94EE(cont, a1, a2)`**
  ```
  *(uint8_t  *)0x2000BEC0 = 1;       // block+4
  *(uint16_t *)0x2000BEC4 = a2;      // block+8
  *(uint32_t *)0x2000BEC8 = a1;      // block+12
  a0 = 0; tail (*cont)();            // jr to the continuation passed in a0
  ```
  (config block base `0x2000BEBC`)
- **`0x9508()`**
  ```
  p = alloc_9410(3);
  *(void**)0x2000BECC = p;
  if (!p) return;
  p[0]=435; p[6]=435; p[2]=80; p[4]=80; p[8]=130; p[10]=0; p[12]=0;  // halfword offsets
  tail 0x93AA();
  ```

`0x9410` allocator, `0x93AA` post-init hook.

## Verification

- `test.py` drives the real instructions in `rv.py` (16,000 total cases):
  - `0x94EE` (10,000) — random `a1`/`a2` and an even continuation stub; asserts the three
    writes (byte 1, halfword `a2`, word `a1`) and that control tail-jumps to the continuation
    with `a0 == 0`;
  - `0x9508` (6,000) — `0x9410`/`0x93AA` as boundaries; asserts the allocator arg (3), the
    stored pointer at `0x2000BECC`, and for a non-null buffer the seven halfword table entries
    and the `0x93AA` tail (null → early return).
  - All pass.

Offline static analysis only; no hardware was accessed.
