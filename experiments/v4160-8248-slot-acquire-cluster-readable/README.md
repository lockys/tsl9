# 0x8248 / 0x828C / 0x829E — slot-acquire guard + state getters

Reconstruction of a range-guarded one-shot slot-acquire routine (`0x8248`) and two adjacent state
byte getters (`0x828C`, `0x829E`).

## Behavior

- **`0x8248(value, lo, hi, slot, payload)`** — range-guarded slot acquire:
  - if `value < lo || value > hi` (out of range): release a held slot (`if (*slot) *slot = 0`) and
    return;
  - else if `*slot != 0` (already held): return;
  - else take the slot (`*slot = 1`) and call `check_d052(value, lo, hi, slot)`; if it returns `4`,
    tail-dispatch `0x167A6(payload)`. Otherwise the slot stays held and it returns.
- **`0x828C()`** — return `[0x2000BFB4] >= 4 ? 1 : 0`.
- **`0x829E()`** — return `(uint8)[0x2000BFB5]`.

## Verification

- `0x828C` / `0x829E` — 5,000 iterations each in `rv.py`, random state byte, asserting the result.
- `0x8248` — 20,000 iterations with **boundary injection**: `0xD052` and the tail target `0x167A6`
  are stops; `0xD052`'s return is injected, and reaching `0x167A6` is recorded as the dispatch
  terminal. Inputs span in-range and both out-of-range sides, slot held/free, and `0xD052` returning
  4 / non-4. The terminal kind (`ret` vs `dispatch`), the final `*slot` value, and (on dispatch) the
  `payload` argument all match the model. All 30,000 pass.

Offline static analysis only; no hardware was accessed.
