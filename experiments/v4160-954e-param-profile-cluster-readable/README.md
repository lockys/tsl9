# 0x954E / 0x96A2 — parameter-profile builders

Reconstruction of two parameter-profile builders. Each allocates a buffer via `0x9410`, stores
it in the shared profile pointer slot `0x2000BECC` (also written by `0x9508`), fills a fixed
table of halfword constants, and tail-calls the post-init hook `0x93AA`. They are alternative
profiles for different operating modes; a null allocation returns early.

## Behavior

- **`0x954E()`** — `p = alloc_9410(6); [0x2000BECC] = p; if (!p) return;` then 16 halfwords
  `{0:870, 2:100, 4:0, 6:730, 8:100, 10:0, 12:580, 14:100, 16:100, 18:580, 20:100, 22:100,
  24:580, 26:100, 28:0, 30:0}`; `tail 0x93AA`.
- **`0x96A2()`** — `p = alloc_9410(8); [0x2000BECC] = p; if (!p) return;` then 22 halfwords
  `{0:523, 2:50, 4:0, 6:587, 8:50, 10:0, 12:659, 14:50, 16:0, 18:698, 20:50, 22:0, 24:784,
  26:50, 28:0, 30:880, 32:50, 34:0, 36:988, 38:100, 40:0, 42:0}`; `tail 0x93AA`.

## Verification

- `test.py` drives the real instructions in `rv.py` (6,000 total cases, 3,000 each) with
  boundary injection at `0x9410`/`0x93AA`: asserts the allocator size arg (6 / 8), the stored
  pointer at `0x2000BECC`, and — for a non-null buffer — every halfword table entry plus the
  `0x93AA` tail (null allocation → early return with the slot set to 0). All pass.

Offline static analysis only; no hardware was accessed.
