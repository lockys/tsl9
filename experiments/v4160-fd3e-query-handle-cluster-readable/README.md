# 0xFD3E / 0xFD5E / 0xFD64 — record query + handle, and [gp+288] accessors

Reconstruction of a record-query/conditional-handle helper and a byte setter/getter pair.

## Behavior

- **`0xFD3E()`**
  ```
  uint8_t rec[28];                 // stack buffer
  query_82a8(1, 13, rec);          // fill a 13-item record
  if (rec[2] != 0) handle_fba2(rec);
  ```
- **`0xFD5E(v)`** — `[gp+288] = v;`
- **`0xFD64()`** — `return [gp+288];`

`0x82A8` fills the record (selector 1, count 13); `0xFBA2` is the record handler.
`[gp+288]` is `[0x20004120]`.

## Verification

- `test.py` drives the real instructions in `rv.py` (30,000 total cases):
  - `0xFD3E` (20,000) — `0x82A8`/`0xFBA2` as boundaries; asserts the query args `(1, 13, &rec)`,
    simulates the record fill by writing `rec[2]`, and asserts `0xFBA2(&rec)` is invoked iff
    `rec[2] != 0`, else the function returns;
  - `0xFD5E` (5,000) — asserts `[gp+288]` takes the argument byte;
  - `0xFD64` (5,000) — asserts the returned byte.
  - All pass.

Offline static analysis only; no hardware was accessed.
