# 0x09454 — parameter-table allocate + fill

Reconstruction of the original v4.1.60 function at image offset `0x09454..0x094BC` (the `n <= 19` path).

## Behavior

```
if (n > 19) { ... different path ... }
t = 0x9410(n + 1);                 // allocate n+1 6-byte entries
[0x2000BECC] = t;
if (t == 0) return;
for (i = 0; i < n; i++)
    t[i] = { 3000, 40, 80 };       // default record (three 16-bit fields)
t[n].field0 = 0;                   // terminator entry
0x93AA(t);                         // register (tail)
```

It allocates a table of `n+1` 6-byte parameter records via `0x9410`, caches the pointer in the global at
`0x2000BECC`, fills the first `n` records with the default `{3000, 40, 80}`, writes a `0` terminator
into the `(n+1)`-th record, and registers the table through `0x93AA`. The `{3000, 40, 80}` triple
mirrors the connection-parameter defaults seen in the sibling allocator `0x09508`.

## Verification

- `test.py` drives the real instructions from `0x09454` in `rv.py`, with `0x9410` and `0x93AA` as
  boundaries, over 20,000 iterations with `n` in `0..19` and the allocator returning a fixed pointer. It
  asserts the `0x9410(n+1)` call, the global store, every filled entry `{3000, 40, 80}`, the `0`
  terminator at entry `n`, and the tail `0x93AA(t)`. All pass. The `n > 19` branch is noted structurally
  and not tested here.

Offline static analysis only; no hardware was accessed.
