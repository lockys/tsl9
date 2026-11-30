# 0x82D2 — table-driven advertising-field emitter

Reconstruction of the original v4.1.60 function at image offset `0x82D2..0x838C`. It scans two
descriptor-table entries (at `0x2000C794`, stride 4), and for each entry matching the selection
criteria it builds a 2-byte header from the caller's descriptor, copies the descriptor payload into
a scratch record, and hands the assembled record to the emitter `0x8A56`. It returns the type byte
of the last matching entry.

## Behavior

For `i = 0, 1`, entry `e = table[i]` (`0x2000C794 + i*4`):

- `key = e.half@2`, `type = e.byte@4`, `kind = e.byte@5`.
- Entry passes if `key != 0xFFFE` **and** `kind == 2` **and** `type != 0`.
- On pass, `result = type`. If `desc.byte@2 (length) <= 8`, emit:
  - header: `rec[1] = desc.half@0 & 0xFF`;
    `rec[0] = ((desc.half@0 >> 8) | (desc.byte@11 << 4)) & 0xFF`;
  - `copy_76(&rec[2], desc + 3, length)` (provider `+76`);
  - `emit_8a56(key, 192, rec, length + 2)`.
- Return `result` (type byte of the last passing entry, or 0).

## Verification

- `test.py` drives the real instructions from `0x82D2` in `rv.py` over 20,000 iterations with
  **boundary injection**: the provider copy (`[0x4004C]`, stubbed) and the emitter `0x8A56` are
  stops; each call's arguments — and, for `0x8A56`, the two header bytes it is handed — are recorded
  and compared against an independent model, along with the return value. Inputs bias toward the
  selection boundaries (`key == 0xFFFE`, `kind == 2`, `type == 0`, `length` around 8). The full
  ordered event list (`copy` then `emit` per matching entry) and the return value match exactly.
  All pass.

Offline static analysis only; no hardware was accessed.
