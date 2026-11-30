# 0x1824C — per-characteristic sensor poll dispatcher

Reconstruction of the original v4.1.60 function at image offset `0x18232`/`0x1824C..0x1842E` (entry
`0x18232` sets up the descriptor copy; `0x1824C` is the prologue). ~130 instructions across two
near-identical branches.

## Behavior

Given a characteristic index `idx` (0..9):

1. **Guard**: `idx > 9` → return.
2. **Descriptor copy**: `provider+76(dest, (*(gp+84)) + (idx+2)*8, 8)` — copy this characteristic's
   8-byte descriptor slot out of the table at `*(gp+84)`.
3. **Validity**: the copied `dest[6]` must equal `0x5A` (90); otherwise skip straight to the tail.
4. **Frame read**: `0x82A8(1, cmd, &frame)` with `cmd = 16` for `idx <= 4` and `cmd = 17` for
   `idx >= 5` (two branches share the same structure with different threshold/flag globals).
5. **Comparisons** (structural): extract four 12-bit fields from the frame — the same packing as
   `0x17CF4` (`f0=((w1&0x7F)<<5)|(w0>>27)`, `f1=(w1>>8)&0xFFF`, `f2=w1>>20`, `f3=w2&0xFFF`) — and
   `sltu`/`slt` each against a stored threshold, writing the boolean result to a per-field global flag.
6. **Change-detect tail**: if either pending flag (`[0x2000C932]`, `[0x2000C944]`) is set, `0x9454(1)`
   then schedule a recheck via `0x9124(cb, 1, 50, 0)`; otherwise `0x9508(0)` acknowledges.

## Verification

- `test.py` drives the real instructions from `0x18232` in `rv.py`, with `provider+76` (emulated as a
  real copy) and `0x82A8` as boundaries, **stopping at the first frame read**. Over all indices `0..9`
  plus 50 random out-of-range indices it asserts: the `idx > 9` return; the descriptor-copy source
  address `(*(gp+84)) + (idx+2)*8` and length 8; and the frame-read command (`16` for `idx<=4`, `17`
  for `idx>=5`). The copied `dest[6]` validity marker is exercised (set to `0x5A`). All pass.
- **Scope**: the threshold-comparison and change-detect-schedule tail spans ~16 PC-relative global
  flag/threshold bytes; it is transcribed structurally from the disassembly and is **not** differentially
  tested here (the field-extraction packing is independently verified in `v4160-17cf4-*`, and the
  schedule/ack boundaries in prior reconstructions).

Offline static analysis only; no hardware was accessed.
