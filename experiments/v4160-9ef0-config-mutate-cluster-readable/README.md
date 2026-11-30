# 0x9EF0 / 0x9F12 — config mutators (checksum program / normalize)

Reconstruction of two config mutators over the 8-byte flash config at `0x8077B00` (`word0`,
`word1`). Each reads the config (`0x9E84`), optionally rewrites it (`0x9E5C`), and re-validates the
device id (`0x937E`).

## Behavior

- **`0x9EF0(sig)`** — program the stored device-id checksum: read the config, set the **high
  halfword of `word0`** (the checksum compared by `0x937E`) to `sig`, write the block back, then
  re-validate.
- **`0x9F12()`** — normalize / repair the config: clear `gp[169]`; read the config; unless
  (`word0` byte@offset1 `== 16` **and** `word1` byte@offset0 `== 0`), set `word0`'s byte@1 to 16 and
  `word1`'s byte@0 to 0 and write back; always re-validate.

## Verification

- `test.py` drives the real instructions in `rv.py` (20,000 total cases) with `0x9E84` / `0x9E5C` /
  `0x937E` modelled as config read / write / validate boundaries over a shared state:
  - `0x9EF0` — 10,000 iterations, random `sig` / `word0` / `word1`; asserts the event order
    `[read, write, validate]` and that the written `word0` has its high half replaced by `sig` while
    `word1` is unchanged.
  - `0x9F12` — 10,000 iterations (30% biased to the already-normalized state); asserts the write
    happens exactly when the normalize condition is unmet, the written bytes, that `gp[169]` is
    cleared, and that `0x937E` is always called.
  - All pass.

Offline static analysis only; no hardware was accessed.
