# 0x101DE — raise deferred-work event

Reconstruction of the original v4.1.60 function at image offset `0x101DE..0x10274`. This is the
producer side of the deferred pump `0x1016E` (`v4160-1016e-deferred-pump-readable`).

## Behavior

Given an event `type` (0..3) it checks the matching capability bit in the connection struct
`*(gp+84)`; if enabled it raises the pending flag `gp[304+type]`, runs the event's immediate handler,
and tail-calls the pump:

| type | capability bit | flag | handler |
|------|----------------|------|---------|
| 0 | `struct[3] & 0xC0` | `gp[304]` | `0xBD6E()` |
| 1 | `struct[1] & 0x03` | `gp[305]` | `0xCC8C(1, 0)` |
| 2 | `struct[6] & 0x20` | `gp[306]` | `0xF688(1, 1)` |
| 3 | `struct[7] & 0x40` | `gp[307]` | `0xF6BA(1, 1)` |

After the immediate handler it tail-calls `0x1016E()` to drive the pump. An unknown type, or a clear
capability bit, returns without raising anything. The `gp[304..307]` flags and `0xBD6E/0xCC8C/0xF688/
0xF6BA` handlers are exactly the four the pump drains, confirming this as the matching producer.

## Verification

- `test.py` drives the real instructions from `0x101DE` in `rv.py`, with the four handlers and the
  pump `0x1016E` as boundaries, over 20,000 iterations randomizing the type (hitting `0..3` and
  out-of-range) and the four struct capability bytes. It asserts, per type: the handler call with its
  exact args **iff** the capability bit is set, the tail `0x1016E()`, and that exactly `gp[304+type]`
  is raised (others untouched). All pass.

Offline static analysis only; no hardware was accessed.
