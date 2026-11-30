# 0x12C58 — ISR slot-scan dispatcher

Reconstruction of the original v4.1.60 function at image offset `0x12C58..` (a large interrupt-driven
scan loop).

## Behavior

Walks a 32-entry pending-message table at RAM `0x2000C038` (12-byte stride). For each non-empty slot
(16-bit id field non-zero):

1. **Copy under lock** — `csrc mstatus, 136` (disable the relevant interrupts), `provider+76(buf, slot,
   12)` to copy the entry out, clear the slot id (`*slot = 0`), `csrs mstatus, 136` (re-enable).
2. **Validate** — `0x82D2(buf)`; a non-zero result skips the entry.
3. **Decode** — on a valid entry:
   - `hw != 1` → sub-handler `0x12D78` (handler A);
   - `hw == 1` and `buf[2..4] == {4, 181, 98}` (command magic):
     - selector `buf[5] == 0` → `0x12D0E` (handler B);
     - selector `buf[5] == 90` → `0x12D4C` (handler C);
     - other selector → skip;
   - `hw == 1` but magic mismatch → skip.

This is the device's deferred-message pump run from interrupt context: producers drop 12-byte entries
into the table, and this scan drains and dispatches them atomically.

## Verification

- `test.py` drives the real instructions from `0x12C58` in `rv.py` (with a CSR dict so `csrc`/`csrs`
  execute), with `provider+76` (emulated as a real copy), `0x82D2`, and the three sub-handler entries
  (`0x12D0E`/`0x12D4C`/`0x12D78`) as boundaries. Over 10,000 iterations it populates slot 0 with a
  controlled 12-byte entry (others empty) and randomizes the `hw`, the magic bytes, the selector, and
  the `0x82D2` result. It asserts: the `provider+76(buf, slot0, 12)` copy, the cleared slot id, the
  `0x82D2(buf)` call, and the correct sub-handler (or skip) for every `(hw, magic, selector, valid)`
  combination.
- **Scope**: the three sub-handlers' internals and the loop continuation past a dispatch are
  transcribed structurally from the disassembly and treated as leaves here. All checked cases pass.

Offline static analysis only; no hardware was accessed.
