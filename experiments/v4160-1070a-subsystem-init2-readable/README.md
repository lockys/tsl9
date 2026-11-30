# 0x1070A — subsystem init / reset

Reconstruction of the original v4.1.60 function at image offset `0x1070A..0x10748`.

## Behavior

```
0x10032();                         // sub-init
0x1061C();                         // clear flag + re-arm (v4160-105d0-*)
provider+72(&0x2000BFB8, 0, 12);   // zero the 12-byte state block
0x9AF0();                          // sub-init
0x90B0(&0x9B36);                   // arm handler 1
0x90B0(&0x107C0);                  // arm handler 2 (tail)
```

A straightforward bring-up: run two sub-inits, clear a 12-byte state block at `0x2000BFB8` (the same
flag region `0x1061C`/`0x10630` use), then register two handlers via `0x90B0`. The handler addresses
are PC-relative (`auipc 0x10730 + 1030 = 0x9B36`, `auipc 0x1073E + 130 = 0x107C0`).

## Verification

- `test.py` drives the real instructions from `0x1070A` in `rv.py`, with `0x10032`/`0x1061C`/
  `provider+72`/`0x9AF0`/`0x90B0` as boundaries (`provider+72` emulated as a fill). The function takes
  no inputs, so a single run is exhaustive. It asserts the exact ordered call list, the `provider+72`
  arguments (`0x2000BFB8, 0, 12`) and the zeroed block, and the two `0x90B0` arm targets `0x9B36` and
  `0x107C0` (validating the auipc computations). Passes.

Offline static analysis only; no hardware was accessed.
