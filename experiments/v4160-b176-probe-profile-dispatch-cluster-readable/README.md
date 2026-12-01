# 0xB176 / 0x9792 / 0xB1B0 — probe-gated profile dispatch

Reconstruction of a probe-gated dispatcher, its profile-select wrapper, and a mode getter.

## Behavior

- **`0xB176(mode)`**
  ```
  if (probe_d052() == 1) {
      [gp+196] = mode; [gp+197] = mode;
      if (mode == 0) reset_f666();
      profile_select_9792(mode);
  } else {
      fallback_9508();
  }
  tail 0x13D48(0);
  ```
- **`0x9792(on)`** — `tail 0x9454(on ? 250 : 2);`
- **`0xB1B0()`** — `return [gp+196];`

`0xD052` probe, `0xF666` reset-hook, `0x9454` profile-select, `0x9508` fallback profile
builder (reconstructed earlier), `0x13D48` deferred-work entry.

## Verification

- `test.py` drives the real instructions in `rv.py` (42,000 total cases):
  - `0xB176` (30,000) — random mode/probe; boundary injection at `0xD052`/`0xF666`/`0x9792`/
    `0x9508`; asserts the `[gp+196]`/`[gp+197]` writes on the probe==1 path, the call sequence
    (`f666` only when mode==0, then `9792(mode)`; else `9508`), and the `0x13D48(0)` tail;
  - `0x9792` (8,000) — asserts the `0x9454(250|2)` tail by `on`;
  - `0xB1B0` (4,000) — asserts the returned `[gp+196]` byte.
  - All pass.

Offline static analysis only; no hardware was accessed.
