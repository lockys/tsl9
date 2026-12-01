# 0xAB08 / 0xAB5E / 0xAB68 / 0xAB72 — sub-state setter + getters

Reconstruction of a generic connection sub-state setter (notify-once + timeout timer) and
three plain status-byte getters.

## Behavior

**`0xAB08(flag_ptr, state_ptr, new_state, event_code, timer_cb)`**

```
if (*state_ptr == new_state) return;            // no change
if (new_state != 0) {
    if (*flag_ptr == 0) {                        // notify only on first entry
        *flag_ptr = 1;
        dispatch_167a6(event_code);
    }
    sched_cancel_90b0(timer_cb);                 // turning on -> drop timeout
} else {
    sched_add_9124(timer_cb, 0, 1000, 0);        // turning off -> arm 1000-tick timeout
}
*state_ptr = new_state;
```

- **`0xAB5E()`** — `return (uint8)[0x2000BEE9];`
- **`0xAB68()`** — `return (uint8)[0x2000BEE8];`
- **`0xAB72()`** — `return (uint8)[0x2000BEE7];`

`0x167A6` event dispatch, `0x9124` scheduler add, `0x90B0` scheduler cancel.

## Verification

- `test.py` drives the real instructions in `rv.py` (18,000 total cases) with boundary
  injection at `0x167A6`/`0x9124`/`0x90B0`:
  - no-change early return (3,000) — no boundary calls, state preserved;
  - turn-on with flag clear (3,000) — asserts `dispatch(event_code)` then `cancel(timer_cb)`,
    `*flag_ptr==1`, `*state_ptr==new_state`;
  - turn-on with flag set (3,000) — asserts `cancel(timer_cb)` only, flag unchanged;
  - turn-off (3,000) — asserts `sched_add(timer_cb, 0, 1000, 0)`, `*state_ptr==0`;
  - getters `0xAB5E`/`0xAB68`/`0xAB72` (2,000 each) — assert the returned byte.
  - All pass.

Offline static analysis only; no hardware was accessed.
