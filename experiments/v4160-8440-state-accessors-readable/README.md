# 0x8440 / 0x81AA / 0x820C / 0x821E / 0x828C / 0x829E — small state accessors

Reconstruction of six tiny getters/setters (image offsets `0x8440`, `0x81AA`, `0x820C`, `0x821E`,
`0x828C`, `0x829E`). These are the small state primitives used as boundaries throughout the firmware
(and in many earlier reconstructions, e.g. `0x8440()` is the "connected" query in `0x17320`/`0x171DE`).

## Behavior

| Fn | Behavior |
|----|----------|
| `0x8440()` | `return gp[364];` — the connection "connected" flag (set by `0x17344`) |
| `0x81AA()` | `return gp[167];` |
| `0x820C(idx)` | `if (idx <= 2) gp[193 + idx] = 0;` — clear a per-slot state byte |
| `0x821E(idx)` | `if ((*(gp+84))[4] & 8) return 0; if (idx > 2) return 0; return gp[193 + idx] < 3;` |
| `0x828C()` | `return [0x2000BFB4] >= 4;` — a retry/attempt counter threshold check |
| `0x829E()` | `return [0x2000BFB5];` |

`0x821E` is a slot-readiness predicate: it returns false while the connection is busy (`struct[4] & 8`)
or the index is out of range, otherwise whether the slot state byte is below 3.

## Verification

- `test.py` drives the real instructions for all six in `rv.py` (pure, no boundaries), over 20,000
  iterations with randomized `gp[]`/global/struct bytes and index arguments. It asserts each return
  value (and `0x820C`'s write) against the model. All pass.

Offline static analysis only; no hardware was accessed.
