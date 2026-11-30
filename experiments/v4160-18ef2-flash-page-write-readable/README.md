# 0x18EF2 — flash page-program (256-byte write)

Reconstruction of the original v4.1.60 function at image offset `0x18EF2..0x18F54`. This is the
data-write primitive the flash write sequence `0x9C0A` (and the lifecycle wrapper `0x197BE`) call
after `0x18E98` (unlock) / `0x18E90(49)` (command) / `0x18EC4(addr)` (page setup). It programs one
256-byte page into the flash-mapped window, driving the on-chip flash controller at MMIO
`0x40022000`.

## Behavior

`0x18EF2(addr, buf)`:

1. page-align the destination: `addr &= ~0xFF`;
2. `[0x40022010] |= 0x10000` — program-enable;
3. `while ([0x4002200C] & 1)` — wait while the controller is busy;
4. `while ([0x4002200C] & 2)` — wait while the write FIFO is not ready;
5. for `off = 0, 4, … 252` (64 words = one 256-byte page):
   - `*(uint32_t*)(addr + off) = *(uint32_t*)(buf + off)` — store the word **through the flash
     window** (the data goes to the mapped flash address, not a data register);
   - `while ([0x4002200C] & 2)` — wait after each programmed word;
6. `[0x40022010] |= 0x200000` — program-done;
7. `while ([0x4002200C] & 1)` — wait while busy;
8. `[0x40022010] &= ~0x10000` — clear program-enable.

Status register `0x4002200C`: bit0 = controller busy, bit1 = write FIFO not ready.

## Verification

- `test.py` drives the real instructions from `0x18EF2` in `rv.py` over 5,000 iterations,
  randomizing the destination page (`0x0807xx00`), the in-register address (page offset bits set,
  to confirm the op page-aligns it), the prior `[0x40022010]` value, and the 64-word source buffer.
  With the status bits pre-cleared (so every busy/FIFO poll exits), it asserts: the full 256-byte
  page is copied verbatim to the page-aligned destination, and the final `[0x40022010]` equals
  `(old | 0x10000 | 0x200000) & ~0x10000`. All pass.

Offline static analysis only; no hardware was accessed.
