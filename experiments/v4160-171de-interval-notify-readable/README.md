# 0x171DE — connection-interval compute + notify

Reconstruction of the original v4.1.60 function at image offset `0x171DE..0x172B4`. Called by the
flags handler `0x172B6` and others; `struct = *(gp+84)`.

## Behavior

```
if (0x8440() == 0) return;                       // not connected
type = struct[3] & 15;
if (type == 15) {                                // special type, extra gating
    if (0xABF2() != 0) {
        if ((struct[8] & 16) == 0) return;
        if (0x9FC2() == 0) return;
    }
    s0 = 1;                                       // effective type
} else s0 = type;
r = provider+56();                                // entropy
// per-type base interval / modulus:
//   s0<=1 -> 2000 / 1001 ;  s0==2 -> 3000 / 2001 ;  s0>=3 -> (s0-2)*5000 / 5001
if (struct[4] & 1) base += r % mod;               // randomise within the window
interval = base * 1000 / 625;                     // scale to ticks
provider+88(gp[365], 1, interval);                // program interval
provider+88(gp[365], 2, 80);                      // + fixed 80 (tail)
```

This is a BLE-style connection-interval selector: it picks a base interval by connection-type, adds a
random jitter (when enabled), scales by `1000/625`, and programs the result (plus a fixed second
parameter) through provider slot +88. The `type == 15` branch funnels the special/unknown type to the
smallest interval class after passing two liveness checks.

## Verification

- `test.py` drives the real instructions from `0x171DE` in `rv.py`, with `0x8440`/`0xABF2`/`0x9FC2`/
  provider `+56`/`+88` as boundaries, over 20,000 iterations randomizing all four callee returns, the
  type nibble (hitting `0,1,2,3,7,14,15`), the `struct[4]`/`struct[8]` flag bytes, and `gp[365]`. It
  compares the full ordered event list — including the `type==15` gating paths and the two
  `provider+88(gp[365], …)` calls with the computed interval — against an independent model (which
  reproduces the real 32-bit `mul`/`divu`/`remu`). All pass.

Offline static analysis only; no hardware was accessed.
