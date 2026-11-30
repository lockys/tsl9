# 0x1995C — flag-field dispatcher with XOR-tagged return

Reconstruction of the original v4.1.60 function at image offset `0x1995C..0x199E0`.

## Behavior

The argument `code` is tested one bit at a time, in a fixed priority order. Each branch runs a
distinct provider action and returns a value that XORs a per-branch tag into the original `code`
(letting the caller recover both which branch ran and the input it carried):

| Condition (first match wins) | Side effects | Return |
|---|---|---|
| `code & 0x8000` (bit 15 / int16 sign) | `prov108()`; if nonzero → `prov104()` | `0x8000 ^ code` |
| `code & 1` (bit 0) | none | `code ^ 1` |
| `code & (1<<13)` | `prov492()`; `0x197B8()` (→ `0x1929A(3)`); `prov88(gp[388], 0x2000, 0x2EE00)` | `0x2000 ^ code` |
| `code & (1<<14)` | `prov88(gp[388], 0x4000, 1600)` | `0x4000 ^ code` |
| otherwise | none | `0` |

The sign test comes from `slli a1,16; srai 16; bgez` (bit 15); bit 13 from `slli a1,18; bgez`;
bit 14 from `slli a1,17; bgez`.

## Verification

- `test.py` drives the real instructions from `0x1995C` in `rv.py`, with the four provider slots
  (+108/+104/+492/+88) and `0x197B8` as boundaries, over 20,000 fully-randomized `code` values
  (plus a randomized `prov108` result and `gp[388]` byte). It compares both the ordered side-effect
  event list and the returned value against an independent Python model. All pass.

Offline static analysis only; no hardware was accessed.
