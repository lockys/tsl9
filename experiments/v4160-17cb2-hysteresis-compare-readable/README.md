# 0x17CB2 — hysteresis comparator

Reconstruction of the original v4.1.60 function at image offset `0x17CB2..0x17CF2`. It is the helper
`0x17CF4` calls four times (one per monitored field) to debounce a value against a threshold.

## Behavior

Arguments: `flag` (`a0`, `&pending byte`), `mode` (`a1`), `word` (`a2`, `&status word`),
`mask_hi` (`a3`), `mask_lo` (`a4`), `value` (`a5`), `thr` (`a6`).

```
if (*flag == 0) return;                      // nothing pending
if (|value - thr| > 5) {                     // moved beyond the +/-5 hysteresis band
    if (mode != 0) { *flag = (value > thr);  if (value >  thr) *word |= mask_hi; }
    else           { *flag = (value <= thr); if (value <= thr) *word |= mask_lo; }
} else {
    *flag = 0;                               // within band: clear the pending flag
}
```

The band test is the firmware's unsigned trick `(value - thr + 5) > 10`. When the value crosses out
of the ±5 band it latches the new direction into `*flag` and OR-marks the status `*word` with the
per-direction mask; staying within the band clears the pending flag. `mode` selects which edge
(rising vs falling) the flag/mask track.

## Verification

- `test.py` drives the real instructions from `0x17CB2` in `rv.py` (pure, no boundaries), over 20,000
  iterations randomizing the pending flag, `mode`, the status word, both masks, and the `value`/`thr`
  pair (60% drawn within ±12 of the threshold to exercise the band edges). It asserts the resulting
  flag byte and status word against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
