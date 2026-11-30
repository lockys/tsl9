# 0x17476 — flag-field dispatcher (sibling of 0x1995C)

Reconstruction of the original v4.1.60 function at image offset `0x17476..0x174EC`. It shares the
structure of `0x1995C` (`v4160-1995c-*`): a 16-bit `code` is tested bit by bit in priority order, each
branch runs a distinct provider action and returns the code with a per-branch tag XORed in.

## Behavior

| Condition (first match) | Side effects | Return |
|---|---|---|
| `code & 0x8000` (bit 15) | `prov108()`; if nonzero → `prov104()` | `0x8000 ^ code` |
| `code & 1` (bit 0) | `prov464()`; `prov460(&0x2000C7AA, [0x2000C7A9], 255, 255)` | `code ^ 1` |
| `code & 2` (bit 1) | `0x173EE(1)` (connection teardown) | `code ^ 2` |
| otherwise | none | `0` |

The bit-0 branch fills a buffer at `0x2000C7AA` (with `0xFF, 0xFF` fills keyed by the id byte at
`0x2000C7A9`); the bit-1 branch invokes the connection teardown reconstructed in
`v4160-173ee-conn-teardown-readable`.

## Verification

- `test.py` drives the real instructions from `0x17476` in `rv.py`, with providers `+108/+104/+464/
  +460` and `0x173EE` as boundaries, over 20,000 fully-randomized `code` values (plus a randomized
  `prov108` result and `0x2000C7A9` byte). It compares both the ordered side-effect event list and the
  returned value against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
