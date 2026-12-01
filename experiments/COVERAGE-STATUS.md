# v4.1.60 reconstruction coverage status (2026-12-01)

Snapshot of how much of the v4.1.60 image's app-level code has a readable-C reconstruction.

## Method

- `linear.asm` is the verified linear disassembly (image base 0x8000; app range 0x8000..0x20000).
- "mentioned" = any address `0x8000..0x1FFFF` that appears in any `experiments/**/*.{c,md,py}`
  (so bundled functions inside a cluster dir count as covered, not just the dir-name base).
- Targets = every `jal`/`j`/`jr` destination in the listing.

## Findings

- **Call/jump targets at a function boundary (preceded by `ret`/`j`/`jr`/`jalr`/`mret`):
  0 remain unmentioned.** Every function reached by a direct call or tail-jump has a
  reconstruction.
- Of 1030 distinct `jal`/`j`/`jr` targets in the app range, 998 are mentioned; the remaining
  ~32 are *internal* branch labels inside already-reconstructed functions (loop heads,
  early-return joins), not standalone entries.
- The 19 `addi sp,sp,-N` prologues that are not individually mentioned are all mid-function
  continuation prologues (the second prologue after an early-return guard), reached by
  fall-through/branch from an enclosing entry that is covered — none are `jal`/`j`/`jr`
  targets.
- `compile_check_readable.py`: 766 translation units, 0 failures.
- Regression spot-check (15 random reconstruction `test.py`): all pass.

## Interpretation

App-level, statically call-reachable functions appear fully reconstructed. Remaining
not-yet-reconstructed code, if any, would be reachable only indirectly through the runtime
provider function table at 0x40000 (BLE-stack API pointers populated at init) or ROM, whose
targets are not statically resolvable from this image and are treated as opaque boundaries in
the reconstructions.

All work is offline static analysis; no hardware was accessed and the BIN was never executed.
