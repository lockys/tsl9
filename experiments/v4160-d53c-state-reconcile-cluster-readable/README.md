# 0xBCEC / 0xBCF6 / 0xBD00 / 0xD53C — state reconcile + accessors

Reconstruction of three byte accessors and the state-reconciliation notifier `0xD53C` that uses them.

## Behavior

- **`0xBCEC()`** — return `(uint8)[0x2000BEFC]`.
- **`0xBCF6()`** — return `(uint8)[0x2000BEFD]`.
- **`0xBD00(v)`** — `[0x2000BEFD] = (uint8)v`.
- **`0xD53C()`** — reconcile a reported state with the desired flag `gp[240]` and notify on
  agreement: `s = query_bcec()` (reads `0x2000BEFC`);
  - if `gp[240] != 0` **and** `s != 0`: `gp[241] = 1`; tail `0xE220(76, 1, 0)`;
  - if `gp[240] == 0` **and** `s == 0`: `gp[241] = 0`; tail `0xE220(77, 1, 0)`;
  - otherwise (mismatch) return.

## Verification

- `test.py` drives the real instructions in `rv.py` (35,000 total cases):
  - `0xBCEC`/`0xBCF6`/`0xBD00` (5,000 each) — assert the getter returns / setter writes the byte.
  - `0xD53C` (20,000) — `0xBCEC` runs natively over the seeded `0x2000BEFC`; `0xE220` is a terminal
    stop. For all `gp[240]`/state combinations, asserts the terminal (ret vs `e220(76/77,1,0)`) and
    the `gp[241]` write. All pass.

Offline static analysis only; no hardware was accessed.
