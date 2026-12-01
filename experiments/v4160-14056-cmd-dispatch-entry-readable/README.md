# 0x14056 — command dispatcher, entry classifier (slice 1)

`0x14056` is the large **1008-instruction** monolithic command dispatcher (192-byte frame),
entered as `0x14056(a0, cmd=a1, a2, a3)`. It is the 3124-byte span `0x14056..0x14C8A` that the
byte-identical source build currently carries as an **opaque** payload. This is the first
readable slice: the top-level command-routing prologue (`0x14056..0x140BA`, incl. the `cmd>85`
sub-check at `0x140A6`).

## Behavior (routing)

Saved on entry: `s1=a0, s0=a2, s2=a3`.

```
cmd in {69, 82, 83, 85, 87} -> 0x1408E: tail sub_9c4a(s1, cmd, s0, s2); return
cmd == 168                  -> stage 0x14122
cmd  > 168                  -> stage 0x140DC   (handles 173, 174, ...)
otherwise                   -> stage 0x140BA   (jump-table dispatch)
```

## Verification

- `test.py` drives the real instructions in `rv.py`, **exhaustively over all 256 command
  codes** (×40 random `a0`/`a2`/`a3` each = 10,240 cases), with `0x9C4A`/`0x14122`/`0x140DC`/
  `0x140BA` as boundaries. For every command it asserts the exact next-stage target; for the
  `0x9C4A` route it also asserts the forwarded args `(a0, cmd, a2, a3)`. All pass.

## Note on byte-identical build

The full `0x14056..0x14C8A` span remains an opaque payload in the sealed source build
(`scripts/source-build-support.py` hash-pins the curated manifest; `build-v4160-source-candidate.py`
hard-codes the opaque ranges). Converting it to source that the build compiles byte-identically
would require re-cutting that sealed manifest and matching the original compiler's exact
instruction/compression selection for a 1008-instruction linked function — tracked separately.
This reconstruction documents the span's behavior, verified against the real bytes.

Offline static analysis only; no hardware was accessed.
