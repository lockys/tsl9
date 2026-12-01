# 0xB0BA / 0xB0D0 / 0xB0FC — config-slot block + provider registration

Reconstruction of a config-slot block at `gp+192` (handle byte at `gp+192`, three slot counters
at `gp+193..195`) plus a provider registration. `0xB0FC` initializes the slots and registers a
characteristic whose value callback is `0xB0D0`.

## Behavior

- **`0xB0BA()`** — `tail provider[+72](0x2000BEE0, 0, 12);`
- **`0xB0D0(a0, flag)`**
  ```
  if (!(flag & 1)) return 0;
  for (i = 1..3) if (slot[i] <= 2) slot[i]++;   // bump gp+193..195
  return flag ^ 1;
  ```
- **`0xB0FC()`**
  ```
  provider[+72](&gp192[0], 0, 4);
  gp192[1] = gp192[2] = gp192[3] = 3;
  h = provider[+128](&0xB0D0);     // register, returns handle
  gp192[0] = h;
  tail provider[+556](h, 1, 1600);
  ```

Provider table at `0x40000`: `+72` read, `+128` register, `+556` start/notify.

## Verification

- `test.py` drives the real instructions in `rv.py` (24,000 total cases):
  - `0xB0BA` (3,000) — slot +72 stub; asserts read tail args `(0x2000BEE0, 0, 12)`;
  - `0xB0D0` (15,000) — random flag + 3 slots; asserts the `flag&1` gate, the `<=2` bump of
    each slot, and the `flag^1` return;
  - `0xB0FC` (6,000) — stubs at +72/+128/+556; asserts the read `(&gp192,0,4)`, the
    `gp192[1..3]=3` writes, the register call with the `0xB0D0` callback, the handle store at
    `gp+192`, and the `provider[+556](handle, 1, 1600)` tail.
  - All pass.

Offline static analysis only; no hardware was accessed.
