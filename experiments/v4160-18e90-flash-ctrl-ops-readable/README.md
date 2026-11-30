# 0x18E90 / 0x18E98 / 0x18EB6 / 0x18EC4 — flash-controller ops

Reconstruction of four flash/NVM controller primitives (image offsets `0x18E90`, `0x18E98`, `0x18EB6`,
`0x18EC4`) that drive the on-chip flash controller at MMIO `0x40022000`. These are the ops `0x9C0A`
runs (under interrupt-disable) to commit a config block, and the lifecycle wrapper `0x197BE` uses the
same set.

## Behavior

- **`0x18E90(data)`** — `[0x4002200C] = data;` load the data register.
- **`0x18E98()`** — unlock: write the key sequence `0x45670123` then `0xCDEF89AB` to `[0x40022004]`,
  then the same pair to `[0x40022024]`. (The classic two-word flash-unlock magic, applied to two key
  registers.)
- **`0x18EB6()`** — `[0x40022010] |= 0x8000;` set a control bit (lock/commit).
- **`0x18EC4(addr)`** — a page operation at `addr`: enable (`|= 0x20000`), write the page-aligned
  address `addr & ~0xFF` to `[0x40022014]`, start (`|= 64`), poll `[0x4002200C] & 1` until not busy,
  then disable (`&= ~0x20000`).

## Verification

- `test.py` drives the real instructions for all four in `rv.py` (pure MMIO), over 20,000 iterations.
  It asserts: the `0x4002200C` data store; both `0x40022004`/`0x40022024` key registers ending at the
  second key `0xCDEF89AB`; the `0x40022010 |= 0x8000` bit; and, for the page op (with the busy bit
  pre-cleared so the poll exits), the page-aligned address store and the final `0x40022010` state
  (`(old | 0x20000 | 64) & ~0x20000`). All pass.

Offline static analysis only; no hardware was accessed.
