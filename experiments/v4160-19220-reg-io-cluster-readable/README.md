# 0x19220 / 0x19272 / 0x19282 (+0x19296) — register-I/O cluster

Reconstruction of four tiny helpers at image offsets `0x19220..0x19244`, `0x19272..0x19280`,
`0x19282..0x19294`, and the alias entry `0x19296`. They access the status/data registers of the
peripheral at MMIO `0x40003000` (reached via negative displacements off a `lui 0x40003` base).

## Behavior

- **`0x19220` — register-pair write.** `pre 0x1919C(); [0x40002818] = (val>>16)&0xFFFF;
  [0x4000281C] = val&0xFFFF; tail 0x191AE()`. Sibling of `0x19248` (reconstructed in
  `v4160-19248-*`), but the high half is **not** masked to 4 bits here, and the data registers are
  `0x2818/0x281C` instead of `0x2808/0x280C`.
- **`0x19272` — spin-wait.** Polls the halfword at `0x40002804` until bit 5 (`0x20`, ready) is set,
  then returns.
- **`0x19282` — clear bits.** `status[0x40002804] &= ~mask` (16-bit). `0x19296` is an alternate
  entry (`j 0x19282`) with identical behavior.

## Verification

- `test.py` drives the real instructions in `rv.py`:
  - `0x19220` over 20,000 random `val`, with `0x1919C`/`0x191AE` as boundaries, asserting the ordered
    `pre`→`tail` events and the two MMIO halfwords `(val>>16)&0xFFFF` and `val&0xFFFF`.
  - `0x19272` with a status preloaded with bit 5 set (plus random other bits), asserting it returns.
  - `0x19282` and the `0x19296` alias over random `(status, mask)`, asserting both leave
    `0x40002804 == status & ~mask` (16-bit) and agree with each other.
  All 20,000 iterations pass.

Offline static analysis only; no hardware was accessed.
