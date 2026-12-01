# 0xA4EE — connection-state orchestrator

Reconstruction of the orchestrator that advances the connection state byte `[0x2000BED1]` and
arms/cancels the three timer callbacks reconstructed separately: `0xA3CC` (poll/retry),
`0xA4CC` (classifier, flag 0), `0xA4D8` (classifier, flag 1).

## Behavior

```
0xA4EE(code):
  if (((code - 1) & 0xFF) > 1) {                     // code not in {1,2}
      if ([BED1] != 2) return;
      if (!retry_a38e()) { [BED1] = 1; return; }
      [BED1] = 3; [BED2] = 0;
      delay = (((conn[6] >> 1) & 7) * 1000) + 100;
      tail sched_add(&0xA3CC, 0, delay, 0);
  }
  if (!query_8202()) {
      if ([BED1] != 3) return;
      [BED1] = 2; tail sched_cancel(&0xA3CC);
  }
  f = conn[4];
  if ([BED0] == 0) {                                 // alternate accept gate
      if ((f & 38) != 32) return;
      if ([gp+353] == 0) return;
      if (!guard_8440()) return;
      [BED3] = code; tail sched_add(&0xA4D8, 0, 500, 0);
  }
  [BED0] = 0;
  if (f & 32) { if (f & 6) return; if ([gp+353] == 0) return; }   // schedule A4CC as-is
  else        { if ((f & 6) == 0) return; if ([BED1] == 0) return;
                if ([gp+353] != 0) return; [BED1] = 2; sched_cancel(&0xA3CC); }
  if ((([gp+357] - 1) & 0xFF) > 3) return;           // slot must be 1..4
  [BED3] = code; tail sched_add(&0xA4CC, 0, 500, 0);
```

`0x8202` query, `0x8440` guard, `0xA38E` retry-decision, `0x9124` scheduler add (tail),
`0x90B0` scheduler cancel. The callback addresses (auipc self-refs) resolve to the already
reconstructed `0xA3CC`/`0xA4CC`/`0xA4D8`.

## Verification

- `test.py` drives the real instructions in `rv.py` (120,000 cases) with boundary injection
  at `0x8202`/`0x8440`/`0xA38E`. The driver distinguishes the call-form `0x90B0`
  (fall-through, `ra` into the function → resume) from the tail-form (`ra == DONE` →
  terminal), and treats `0x9124` as the terminal scheduler-add. A full Python reference model
  checks, for random code/predicates/state bytes/gp bytes/conn fields: the exact cancel-event
  sequence, the terminal (`add` with cb+flag+delay+ctx, `cancel_tail`, or `ret`), and the
  final `[0x2000BED0..BED3]` values. All pass.

Offline static analysis only; no hardware was accessed.
