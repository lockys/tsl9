# 0x8B90 — advertising / scan-response control dispatcher

Reconstruction of the original v4.1.60 function at image offset `0x8B90..0x8C80`. It starts (adds)
or stops (removes) an advertising or scan-response set, keyed by a 16-bit handle, tracking the two
channel keys in `gp[150]` (advertising) and `gp[154]` (scan-response) and the channel handle bytes
in `gp[148]`/`gp[152]`. `0xFFFE` marks a free channel slot. Each channel block is
`&gp[148 + idx*4] = { byte handle@0, uint16 key@2 }` (idx 0 = adv, idx 1 = scan-response).

## Behavior

`0x8B90(op, param)`:

- `op < 2` or `op > 4`: no-op.
- `op ∈ {2,3}` — **stop/remove**: require `param[2] == 6`; `key = param[4]`; find the channel whose
  key equals `key` (adv first, then scan-response) — else return; set that channel's key to `0xFFFE`;
  call `0x8B6E(1)`; call `0x13E0E(param[4], 0)`.
- `op == 4` — **start/add**: require `param[2] == 5`; `key = param[10]`; pick the first free channel
  (`gp[150] == 0xFFFE` → 0, else `gp[154] == 0xFFFE` → 1); if none free, call `provider+380(key, param)`
  and return. Otherwise store `key` into that channel, call `provider+80(handle, 4)`, then
  `provider+216(key, &0x00F7, handle)`; finally call `0x8B6E(flag)` where `flag = 1` if a channel
  slot is still free afterwards, else `0`.

## Verification

- `test.py` drives the real instructions from `0x8B90` in `rv.py` over 15,000 iterations with
  **boundary call-recording**: `provider+380/+80/+216`, `0x8B6E`, and `0x13E0E` are stops (their
  returns do not affect control flow, so each is recorded and execution continues at `ra`). Inputs
  span all `op` values 0..6, keys drawn from a pool including `0xFFFE` and the channel keys, and
  `param[2]` around 5/6. The full ordered event list (with each call's arguments, and for
  `provider+216` the `0x00F7` record halfword it is handed) and the final `gp[150]`/`gp[154]` key
  values are compared against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
