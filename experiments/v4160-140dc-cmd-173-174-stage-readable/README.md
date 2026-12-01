# 0x14056 — cmd>168 stage at 0x140DC (slice 2)

Second readable slice of the 1008-instruction dispatcher `0x14056`. Reached from the entry
classifier (slice 1) when `cmd > 168`. Handles commands **173** and **174**; any other value
(169..172, 175..255) falls through to the jump-table dispatch stage `0x140BA`.

Saved on entry: `s1=a0, s0=a2, s2=a3`. The shared epilogue `0x14098` restores and returns.

## Behavior

```
if (cmd != 173 && cmd != 174) -> fall through to 0x140BA;
if (pre_92f2(a2, a3 & 0xFF)) return;              // pre-check; nonzero aborts
sched_cancel_90b0(&0x13F88);
if (cmd == 174) {
    if (cond_81aa()) { config_9ef0(0); periodic_e20c(); }
    notify_13f66(a0, 174, 1);
} else { // 173
    if (cond_81aa()) config_9ef0(0);
    handler_1400c(a0, 173);
}
return;
```

Both 173 and 174 cancel the same callback `0x13F88`. 174 additionally runs the periodic
scheduler `0xE20C` and notifies via `0x13F66`; 173 instead invokes `0x1400C`.

## Verification

- `test.py` drives the real instructions in `rv.py` from `0x14056` (so the entry prologue and
  this stage both execute), with boundary injection at `0x92F2`/`0x81AA` and the calls
  `0x90B0`/`0x9EF0`/`0xE20C`/`0x13F66`/`0x1400C`; `0x140BA` and the `DONE` return are terminal.
  24,000 cases across cmd ∈ {169,170,172,173,174,175,200,255} × random args × pre/cond flags
  assert: the fall-through for unhandled commands, the exact call sequence per branch, the
  `pre_92f2(a2, a3&0xFF)` args, the cancelled callback `0x13F88`, the `config_9ef0(0)` arg, and
  the final `notify_13f66(a0,174,1)` / `handler_1400c(a0,173)` args. All pass.

Offline static analysis only; no hardware was accessed.
