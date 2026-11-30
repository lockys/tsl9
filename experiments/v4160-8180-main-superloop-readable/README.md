# 0x8180 — firmware main super-loop

Reconstruction of the original v4.1.60 function at image offset `0x8180..0x81A8`. This is the
firmware's main super-loop: an infinite loop entered once from the init path (`0x9008` →
`0x8180`, which therefore never returns). Each pass:

1. calls the RAM-resident main handler through the pointer at `[0x20000000]`;
2. calls `0x17002` (pump / scheduler);
3. calls `0x12C58` (deferred-work / ISR drain);
4. kicks the watchdog by writing `0xAAAA` to `[0x40003000]`.

```
0x8180():
  for (;;) {
      (*(void(**)(void))0x20000000)();
      sub_17002();
      sub_12c58();
      *(volatile uint32_t*)0x40003000 = 0xAAAA;
  }
```

## Verification

- Because the function never returns, `test.py` verifies it over a **bounded number of iterations**
  (1, 2, 3, 5, 8). Driving the real instructions in `rv.py`, the resident-handler pointer and the two
  sub-calls are set as stops; the ordered boundary sequence is asserted to be exactly
  `[resident, 0x17002, 0x12C58]` repeated per iteration, and after completing the iterations the
  watchdog register `[0x40003000]` is confirmed to hold `0xAAAA`. All pass.

Offline static analysis only; no hardware was accessed.
