# 0xA204 — connection command dispatcher

Reconstruction of the original v4.1.60 function at image offset `0xA204..0xA2E8`. It is the
connection command dispatcher: driven by the conn-mode flag `gp[172]`, a pending-command counter
`gp[179]`, the connection role/state bits (`conn[4] >> 6`, `conn[9] & 3`), and latched flags
`gp[174]` / `gp[178]` / `gp[180]`, it computes a command code and dispatches it via `0xB6EA`, or on
the `gp[172]` branch issues a fixed command via `0xD05C`. `conn = *(uint8_t**)(gp+84)`.

## Behavior

- **`gp[172] != 0`**: if `a0 == 0` return; if `status_8202() == 0` return; else tail
  `0xD05C(3, 1, 0)`.
- **`gp[172] == 0`, `a0 == 0`** (counter tick): if `gp[179] == 0` return; `gp[179]--`; if still
  non-zero return; else toggle `gp[178]` and go to code selection.
- **`gp[172] == 0`, `a0 != 0`** (arm): if `gp[179] != 0` return; `gp[179] = a0`; set `gp[180]` from
  `conn[4] >> 6` (2→toggle, 3→3, 1→1, 0→0); set `gp[178]` from `conn[9] & 3` (3→`role_56()&1`, 1→1,
  0→0, 2→unchanged); go to code selection.
- **Code selection**: if `gp[180] != 0`: `code = (gp[180]==3) ? (gp[178]?10:12) : (gp[178]?11:9)`;
  tail `0xB6EA(code)`. Else (`gp[180]==0`): if `gp[174] != 0` return; else tail
  `0xB6EA(gp[178] ? 3 : 1)`.

## Verification

- `test.py` drives the real instructions from `0xA204` in `rv.py` over **60,000 iterations** with
  `0x8202` and `provider+56` as injected boundaries and `0xD05C` / `0xB6EA` as terminal stops.
  Every input is fuzzed (`a0`, `gp[172/174/178/179/180]`, `conn[4]`, `conn[9]`, the two injected
  returns). Each case's terminal (ret / `d05c(3,1,0)` / `b6ea(code)`) and the final
  `gp[178]`/`gp[179]`/`gp[180]` bytes are compared against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
