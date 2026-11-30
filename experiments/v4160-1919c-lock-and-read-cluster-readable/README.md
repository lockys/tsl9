# 0x1919C / 0x191AE / 0x191C6 — lock pair + rollover-safe 32-bit read

Reconstruction of three helpers (image offsets `0x1919C`, `0x191AE`, `0x191C6`) for the peripheral
at MMIO `0x40003000`.

## Behavior

- **`0x1919C` — lock.** Set bit 4 (`0x10`) in the status halfword at `0x40002804`.
- **`0x191AE` — unlock.** Clear bit 4 (`0x10`) in the same status halfword.
  These two bracket the register-pair writes `0x19220`/`0x19248` (which call `0x1919C` on entry and
  tail-call `0x191AE` on exit) — a busy/lock bit held across the two-halfword write.
- **`0x191C6` — rollover-safe 32-bit read.** The 32-bit data value lives in two halfword registers
  (high `0x40002818`, low `0x4000281C`). Each register is debounced (read twice until two consecutive
  samples agree). It reads high, low, then high again; if the high word changed between the two high
  samples (a carry/rollover happened mid-read) it re-samples the low word, then returns
  `(high << 16) | low`. This is the classic lock-free two-register atomic counter read, and the
  reconstructed code pointer `0x191C6` is exactly the function stored in the init descriptor built by
  `0x19B56`.

## Verification

- `test.py` drives the real instructions in `rv.py` (pure MMIO), over 20,000 iterations:
  - `0x1919C` / `0x191AE`: preload `0x40002804` with a random halfword, assert bit 4 is set / cleared
    with the other 15 bits preserved.
  - `0x191C6`: preload high/low with random halfwords and assert the return is `(high<<16)|low`.
    With `rv.py`'s static memory the debounce loops settle on the first compare and the high word
    never changes between samples, so the exercised path is the common (no-rollover) case; the
    rollover re-read branch is documented structurally from the disassembly.
  All pass.

Offline static analysis only; no hardware was accessed.
