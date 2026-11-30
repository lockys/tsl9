# 0x1973C / 0x19764 — microsecond delay subsystem

Reconstruction of two related routines at image offsets `0x1973C` and `0x19764`. `0x1973C` derives
the per-microsecond cycle count from the system clock frequency (written into `gp[108]` by the clock
giant `0x1929A`); `0x19764` uses it to busy-wait a microsecond delay on the hardware timer at
`0xE000F000`.

## Behavior

- **`0x1973C()`** — delay calibration:
  - `mhz = gp[108] / 8000000` (`0x7A1200 = 8,000,000`);
  - `(uint8)gp[382] = mhz & 0xFF` — cycles per microsecond;
  - `(uint16)gp[380] = mhz * 1000` — scaled x1000.
- **`0x19764(us)`** — `delay_us` on the timer at `0xE000F000` (CTRL=+0, STATUS=+4, RELOAD=+16,
  AUX=+20):
  - `STATUS &= ~1` (disable); `RELOAD = gp[382] * us`; `AUX = 0`;
  - `CTRL |= 0x10`; `CTRL |= 0x21` (enable + start);
  - `while ((STATUS & 1) == 0) ;` wait for the expiry flag; then `CTRL &= ~1` (stop).

## Verification

- `0x1973C` — `test.py` drives the real instructions in `rv.py` over 20,000 iterations, with
  realistic clock values (8/16/32/48/64 MHz) plus full 32-bit fuzz. It asserts `gp[382]` and the
  halfword `gp[380]` equal the model. All pass.
- `0x19764` — bounded verification over 20,000 iterations: with the expiry flag held clear (so the
  hardware wait loop cannot exit in static memory), execution is driven until it reaches the poll
  loop (`0x1978C..0x19790`) and the deterministic **setup** path is checked: `RELOAD == gp[382]*us`,
  `AUX == 0`, `CTRL == (old | 0x10 | 0x21)`, and the entry `STATUS &= ~1`. The poll + stop tail is
  hardware-timed and documented structurally. All pass.

Offline static analysis only; no hardware was accessed.
