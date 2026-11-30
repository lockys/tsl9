# 0x173A2 — handler-registration init

Reconstruction of the original v4.1.60 function at image offset `0x173A2..0x173EC`.

## Behavior

1. `prov72(&gp[364], 0, 1)` — fill/initialize the region at `gp[364]` (provider +72 is the fill slot).
2. `gp[365] = (byte) prov128(&0x172B6)` — register the handler at `0x172B6` and store the returned
   id byte. The handler address is a PC-relative `auipc a0,0; addi a0,a0,-262`
   (auipc PC `0x173BC − 262 = 0x172B6`).
3. Read a status flag `(*(gp+84))[6] & 1`. If set, tail-call `0x17344(1, 0)`; otherwise return.

This mirrors the handler-setup pattern seen in `0x19B16` (register a code address via a provider slot
and cache the returned id in a `gp[]` byte), here gated on a connection/status flag before kicking a
follow-up via `0x17344`.

## Verification

- `test.py` drives the real instructions from `0x173A2` in `rv.py`, with providers `+72`/`+128` and
  `0x17344` as boundaries, over 20,000 iterations with a randomized registration-id return and a
  randomized status-flag byte at `(*(gp+84))[6]`. It asserts:
  - the ordered events `[p72(&gp[364],0,1), p128(0x172B6)]`, plus `c17344(1,0)` **iff** the flag bit
    is set — the `p128` argument equalling `0x172B6` validates the auipc/addi code pointer;
  - `gp[365]` equals the low byte of the registration id.
  All pass.

Offline static analysis only; no hardware was accessed.
