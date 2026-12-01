# 0xAC0A — connection-mode handler

Reconstruction of a connection-mode handler gated by a global enable byte, forwarding to the
state dispatcher `0xD05C` when disabled and latching/arming a timer when enabled.

## Behavior

```
gate = [gp+354];                      // 0x20004162 enable byte
bit  = ([0x2000C268] >> 8) & 1;       // status-halfword flag

if (gate == 0) {
    if (mode == 0)      tail D05C(1, 1, 0);
    else if (bit == 0)  tail D05C(3, 1, 0);
    else                tail D05C(3, 2, 0);
} else {
    if (query_8202() == mode) return;      // already in target state
    latch_b6f4(13);
    if (mode == 0) return;
    if (bit == 0)  return;
    tail sched_add_9124(&0xAB02, 0, 300, 0);   // arm 300-tick timer, callback 0xAB02
}
```

Helpers: `0x8202` live state-query, `0xB6F4` command latch, `0xD05C` state dispatcher (tail),
`0x9124` scheduler add (tail). The armed timer callback `0xAB02` is the command-latch leaf
reconstructed earlier (`v4160-aad8-flag-clear-notify-cluster-readable`).

## Verification

- `test.py` drives the real instructions in `rv.py` (40,000 cases) with boundary injection at
  `0x8202` (query) and `0xB6F4` (latch), terminal `0xD05C`/`0x9124`/DONE. Random `mode`,
  `gate` (biased to hit both regimes), `[0x2000C268]`, and query value assert, per branch:
  the dispatcher tail and its 3 args, the single `latch(13)`, the early returns, and the
  scheduler tail args `(&0xAB02, 0, 300, 0)`. All pass.

Offline static analysis only; no hardware was accessed.
