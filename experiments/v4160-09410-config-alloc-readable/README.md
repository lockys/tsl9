# 0x09410 — config-table allocator

Reconstruction of the original v4.1.60 function at image offset `0x09410..0x09452`. This is the
allocator that `0x09454` / `0x09508` / `0x0954E` call to (re)allocate their config tables.

## Behavior

```
old = [0x2000BECC];                  // the currently-allocated config pointer
if (old != 0) {
    provider+104(old);               // free the previous allocation
    [0x2000BECC] = 0;
    [0x2000BEC8] = 0;                // reset the bookkeeping globals
    0x93EE();                        // cleanup
}
return provider+112(count * 6);      // allocate `count` 6-byte entries (tail)
```

It implements a "replace" allocation: before allocating a new block it frees whatever config is
currently held (via the heap-free slot +104), clears the two tracking globals, and runs the `0x93EE`
cleanup; then it allocates `count * 6` bytes (each table entry is 6 bytes) through the heap-alloc slot
+112 and returns the new pointer. The caller stores that pointer back into `0x2000BECC`.

## Verification

- `test.py` drives the real instructions from `0x09410` in `rv.py`, with provider `+104`/`+112` and
  `0x93EE` as boundaries, over 20,000 iterations randomizing `count` and the existing pointer. It
  asserts: when a previous pointer exists, the `provider+104(old)` free, the cleared `0x2000BECC` /
  `0x2000BEC8` globals, and the `0x93EE()` cleanup; and in all cases the tail `provider+112(count * 6)`.
  All pass.

Offline static analysis only; no hardware was accessed.
