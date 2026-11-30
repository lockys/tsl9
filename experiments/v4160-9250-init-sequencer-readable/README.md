# 0x9250 — master init sequencer

Reconstruction of the original v4.1.60 function at image offset `0x9250..0x928C`. It calls each
subsystem initializer in a fixed order, then tail-calls the final stage `0x17BF6`. Together with
`0x9008` (`sub_9250(); sub_8180();`) this is the firmware's boot path: run all inits, then enter the
main super-loop.

## Order

`0x18834 → 0x9A42 → 0x1973C (delay calibrate) → 0x9F4C → 0x131C2 → 0x8E88 (BLE init) → 0x9B4E →
0x9958 → 0x9F12 → 0x12D92 → 0x14C8A → 0x154A6 → 0x17040 → 0x173A2 → 0x17BF6 (tail)`.

## Verification

- `test.py` drives the real instructions from `0x9250` in `rv.py` with every call target as a stop.
  It asserts the exact ordered call list equals the 15-entry sequence above (the last being a tail
  call, which terminates the function). Passes.

Offline static analysis only; no hardware was accessed.
