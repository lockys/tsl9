# 0xF47E — generic per-field change handler

Reconstruction of the original v4.1.60 function at image offset `0xF47E..0xF4CE`. This is the generic
per-field change handler shared by the `0xF6xx` characteristic-field family (each field's follow-up —
`0xF688`, `0xF6BA`, `0xF6EC`, … — tail-calls it with its own flag/state pointers and callback). It
records the new value into the field's state byte and, depending on whether the value became non-zero
or zero, either clears the pending flag and fires the field callback, or rebuilds the packet
(`0xF1C2`) and cancels the field timer; it optionally re-notifies via `0x9792` and always tail-calls
the deferred-work entry `0x13D48`.

## Behavior

`0xF47E(flagptr, stateptr, newval, notify, mode, cb)`:

- `*stateptr = newval`;
- if `newval != 0`: if `mode == 0` → `*flagptr = 0`; `cb(0)`;
- else (`newval == 0`): `packet_build_f1c2(0x2000C1D0, 1)`; if `mode == 0` → `timer_cancel_90b0(cb)`;
- if `notify != 0`: `sub_9792(newval)`;
- tail `deferred_13d48(0)`.

## Verification

- `test.py` drives the real instructions from `0xF47E` in `rv.py` over 40,000 iterations with the
  callback, `0x9792`, `0x90B0`, `0xF1C2`, and `0x13D48` as boundaries. For random `newval`, `notify`,
  `mode`, and prior flag, it asserts the ordered event list (`cb(0)` / `f1c2(0x2000C1D0,1)` +
  `cancel(cb)` / optional `9792(newval)` / tail `13d48(0)`), the written state byte, and the flag
  byte. All pass.

Offline static analysis only; no hardware was accessed.
