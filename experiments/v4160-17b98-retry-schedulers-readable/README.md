# 0x17B98 / 0x17BBE / 0x17BC4 — retry-subsystem schedulers & getter

Reconstruction of three small routines (image offsets `0x17B98..0x17BBC`, `0x17BBE..0x17BC2`,
`0x17BC4..0x17BF4`) in the retry subsystem. All callback addresses are PC-relative.

## Behavior

- **`0x17B98()`** — `gp[377] = 0`; schedule `0x176A0` after 100 ticks via `0x9124(0x176A0, 0, 100, 0)`;
  return `gp[378]`.
- **`0x17BBE()`** — plain getter: return `gp[378]`.
- **`0x17BC4(flag)`**:
  - `flag == 0` → tail-call `0x9124(0x178F8, 0, 1500, 0)` (schedule `0x178F8` after 1500 ticks).
  - `flag != 0` → `0x90B0(&0x178F8)` (arm `0x178F8` now), then tail-call `0x1798A(1, 0)`.

`0x176A0` is the periodic retry-register (`v4160-176a0-*`); `0x178F8` is the paired later-stage
handler. The two `0x17BC4` arms both reference `0x178F8` (`auipc 0x17BC8 − 720` and
`auipc 0x17BEA − 754`), differing only in schedule-now-vs-later.

## Verification

- `test.py` drives the real instructions for all four entry behaviours in `rv.py`, with `0x9124`/
  `0x90B0`/`0x1798A` as boundaries, over 20,000 iterations randomizing `gp[377]`, `gp[378]`, and the
  `0x17BC4` flag. It asserts: `0x17B98` clears `gp[377]` and schedules `0x176A0(…,100,…)`; `0x17BBE`
  returns `gp[378]`; `0x17BC4(0)` tail-schedules `0x178F8(…,1500,…)`; `0x17BC4(!=0)` arms `0x178F8`
  and tail-calls `0x1798A(1,0)`. The scheduled/armed addresses validate the auipc pointers. All pass.

Offline static analysis only; no hardware was accessed.
