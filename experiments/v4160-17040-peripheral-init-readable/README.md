# 0x17040 — radio/UART peripheral init

Reconstruction of the original v4.1.60 function at image offset `0x17040..0x171B8` (~100 instructions).

## Behavior

A full peripheral bring-up sequence. Ordered steps (sub-calls as boundaries; the raw MMIO bit-sets on
the `0x40001000` block are summarised):

1. `provider+72(&gp[360], 0, 3)` — zero `gp[360..362]`.
2. `gp[363] = (byte) provider+128(&0x16F00)` — register the `0x16F00` handler, cache its id.
3. `0x9A24(0x40010C00, 256, 24)` — init a RAM block.
4. MMIO `0x40001000`: clear `[0x40000828]`; `[0x4000081C] |= 0x60`; `[0x40000820] |= 0x100`.
5. **Baud divisor**: `[0x4000082C] = gp[108] / 0x7A1200 − 1` (16-bit); `[0x4000083C] = divisor >> 1`;
   `[0x40010800] |= 1`.
6. `0x9A24(0x40011000, 64, 72)`; `0x9A24(0x40011000, 128, 72)`.
7. `0x1904A(2, 6)`; `0x1904A(2, 7)` — configure two channels.
8. `0x18E1C(&cfg)` with `cfg = {192, 0, 12, 1}`.
9. `[0x40010810] = 17`.
10. `0x9A24(0x40010800, …)` ×5 — init the `0x40010800` blocks.
11. `0x196C4(0x40013000, &iocfg)` with `iocfg` halfwords `{.., 260, .., 512, 16, 7}`.
12. `0x1971E(0x40013000, 1)` — enable the I/O peripheral.
13. `provider+80(gp[363], 1)` — enable the registered handler.

The `0x7A1200` divisor base and `gp[108]` source are consistent with a UART/radio baud-rate program;
the handler `0x16F00` address comes from a PC-relative `auipc 0x1705E − 350`.

## Verification

- `test.py` drives the real instructions from `0x17040` in `rv.py`, with the eight distinct callees
  (`provider+72/+128/+80`, `0x9A24`, `0x1904A`, `0x18E1C`, `0x196C4`, `0x1971E`) as boundaries, over
  2,000 iterations randomizing `gp[108]` (kept `>= 0x7A1200` so the divisor is valid) and the handler
  id. It asserts the exact 16-step ordered call list with every explicit argument, the handler address
  `0x16F00`, the `provider+80(gp[363], 1)` enable using the cached id, and the computed baud divisor
  at `0x4000082C` / `0x4000083C`. All pass.

Offline static analysis only; no hardware was accessed.
