# 0x17F80 — notify state machine

Reconstruction of the original v4.1.60 function at image offset `0x17F80..0x1802C`. This is the
notify routine the status dispatcher `0x1802E` tail-calls. It is self-rescheduling via `0x9124` and
at most singly recursive. Its globals live in the `0x2000C9xx` state region (PC-relative,
base = `pc + 0x1FFF5000`).

## Behavior

```
if ([0x2000C932] != 0 || [0x2000C944] != 0)
    tail 0x9124(self, 0, 100, 0);           # busy: retry later, no counter bump
else {
    [0x2000C920].word = [0x2000C92C].word;  # snapshot the published status word
    0x17C4E();
    status = [0x2000C92C]; cnt = [0x2000C927]; code = [0x2000C928];
    if (status != 0) {
        if (code <= cnt) {                   # consume + recurse
            [0x2000C928]=3; [0x2000C927]=0; [0x2000C92C]=0; self();
        } else {
            0x9124(self, 0, 100, 0);
        }
    } else if (cnt < code) {
        0x9124(self, 0, 20, 0);              # reschedule sooner
    }
    [0x2000C927] = [0x2000C927] + 1;         # advance counter (re-read)
}
```

The recursion terminates after one level: the reset clears the status word (`[0x2000C92C]=0`) before
recursing, so the inner call always takes the `status == 0` branch. The two self pointers (`0x17F9C−28`
and `0x18000−128`) and the recursion target all resolve to `0x17F80`.

## Verification

- `test.py` drives the real instructions from `0x17F80` in `rv.py`, with `0x9124` and `0x17C4E` as
  boundaries, over 20,000 iterations randomizing all six globals (the guard bytes weighted toward 0 to
  exercise the body and recursion). It compares the ordered event list (including the correct `0x9124`
  tick argument — 100 for busy/active, 20 for the sooner path — and the recursive `0x17C4E`/`0x9124`
  events) and the final global state (`0x2000C920/C92C/C927/C928`) against an independent recursive
  model. All pass.

Offline static analysis only; no hardware was accessed.
