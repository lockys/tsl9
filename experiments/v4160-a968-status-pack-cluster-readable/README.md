# 0xA968 / 0xA976 / 0xA9BC — status getter + packers

Reconstruction of three leaf status functions reading a contiguous status block at
`0x2000BED1..0x2000BEDB`.

## Behavior

- **`0xA968()`** — return `([0x2000BED1] != 0)` (a boolean presence flag).
- **`0xA976()`** — pack four status bytes into one byte:
  `f0=[0x2000BED8]`, `f1=[0x2000BED9]`, `f2=[0x2000BEDA]`, `f3=[0x2000BEDB]`;
  `r = (f1 in {1,2}) ? 1 : 0`; `r |= f0<<1`; `r |= f2<<3`;
  `r |= (f0 != 0) ? 4 : (f3<<2)`; return `r & 0xFF`.
- **`0xA9BC()`** — two-field classifier:
  `([0x2000BED6]==2 ? 1 : 0) | ([0x2000BED7]==2 ? 2 : 0)`.

## Verification

- `test.py` drives the real instructions in `rv.py` (45,000 total cases):
  - `0xA968` (5,000) — asserts the boolean on a random byte;
  - `0xA976` (30,000) — random `f0..f3`; asserts the packed byte;
  - `0xA9BC` (10,000) — random pair; asserts the two-bit classification.
  - All pass.

Offline static analysis only; no hardware was accessed.
