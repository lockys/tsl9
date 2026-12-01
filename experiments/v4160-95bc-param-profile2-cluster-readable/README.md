# 0x95BC / 0x960E / 0x973C — parameter-profile builders (part 2)

Three more parameter-profile builders in the same family as `0x9508`/`0x954E`/`0x96A2`. Each
allocates via `0x9410`, stores the pointer in the shared profile slot `0x2000BECC`, fills a
fixed halfword table, and tail-calls `0x93AA`. Null allocation returns early (slot set to 0).

## Behavior

- **`0x95BC()`** — `alloc_9410(4)`; 10 halfwords
  `{0:870, 2:110, 4:0, 6:980, 8:110, 10:0, 12:870, 14:110, 16:0, 18:0}`.
- **`0x960E()`** — `alloc_9410(3)`; 7 halfwords
  `{0:1165, 2:130, 4:0, 6:1465, 8:150, 10:0, 12:0}`.
- **`0x973C()`** — `alloc_9410(4)`; 10 halfwords
  `{0:1165, 2:450, 4:255, 6:1165, 8:255, 10:150, 12:1165, 14:255, 16:0, 18:0}`.

## Verification

- `test.py` drives the real instructions in `rv.py` (9,000 total cases, 3,000 each) with
  boundary injection at `0x9410`/`0x93AA`: asserts the allocator size, the stored pointer at
  `0x2000BECC`, every halfword table entry, and the `0x93AA` tail (null → early return). All
  pass.

Offline static analysis only; no hardware was accessed.
