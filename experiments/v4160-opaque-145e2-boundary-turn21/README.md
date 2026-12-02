# 145e2 boundary — incomplete, fail closed

This is **not** the requested completed experiment. The selected candidate is the post-return straight-line region beginning at `0x145e6` and ending with the next call at `0x14632`; a complete bit-level decode, control-flow boundary audit, conditional C dataflow sketch, and branch-displacement negative cases remain undone. In particular, this survey does not establish that the candidate has no other entry points, or prove it has not been separately studied. `bounded_checks_passed` and `passed` are always false; exit status is always 1. `partial_checks_passed` describes only the narrow checks below, not the requested result.

Read prior `v4160-145e2-callee-contract/` and `v4160-145a0-to-slot-dataflow/` for the call boundary. Nothing here establishes that the indirect slot returns, preserves registers, or has any particular memory effects. Even under a legal return, caller-saved registers and return values are unknown, as are stack contents after the slot. No target instructions or hardware are executed or emulated.

Run from repository root, using an indexed local Python:

```
python -B experiments/v4160-opaque-145e2-boundary-turn21/survey.py
python -O -B experiments/v4160-opaque-145e2-boundary-turn21/survey.py
```

The program pins the full 76800-byte BIN before and after reading, base `0x8000`, checks four return-site bytes and explicitly extracts signed JAL immediates for `0x145e2` and `0x14632`. It flips actual in-memory BIN bits in each JAL's opcode, destination register, and displacement and checks that the extracted tuple changes or decoding rejects it. These six mutation checks do not validate compressed instructions, conditional branches, or C semantics. No BIN or pre-existing files are written. `partial_checks_passed` is expected true on the pinned image; this is intentionally insufficient for local or global success.
