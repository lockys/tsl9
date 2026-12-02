# v4.1.60 wrapper at 0x12a6e (offline projection)

The original 50 bytes at `0x12a6e..0x12a9f` are checked against the complete
BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.
The original-address reconstruction already exists in
`src/native/runtime/safe_gap_functions.c`. The separate `projection.c` is a
host behavioral model, **not** firmware ABI or a replacement source file.

After saving the argument and return address, the wrapper calls `0x1070a` and
reloads the argument from shared stack memory. A zero value constructs a 20-byte
stack object, then calls `0x18ba2` with its address; a nonzero value is passed
to `0x16c72`. After that call returns, the wrapper reloads the saved return
address, restores the stack and returns. A synthetic callee can change saved
values or the object; no assertion is made that a real callee does so. The
second call's injected a0 becomes the modeled final a0.

The finite instruction interpreter is compared with host C11/C++17 event
projections, including word and byte write ordering, synthetic callee memory
changes, 32-bit wrapping and four mutated C models. The BIN bytes are pinned;
byte mutations check identity rather than independent opcode semantics. The
models assume successful little-endian ordinary memory accesses and normal
returns with unchanged sp, and track only a subset of registers. Misaligned
synthetic stacks are mathematical cases, not claims about hardware behavior.
No provider behavior, device execution, interrupt, trap, runtime reachability,
or whole-function ABI equivalence is established.

Run from the repository root:

```
python experiments/v4160-call-wrapper-12a6e/test_projection.py
python -O experiments/v4160-call-wrapper-12a6e/test_projection.py
```

The test reuses the previous wrapper test's shared helpers and the local MSVC
and BIN paths in `experiments/v4160-dispatch-classify-148b4/test_iteration.py`.
The local compiler environment may warn that `vswhere.exe` is missing even when
compilation succeeds.

## Special selector composition

`test_special_composition.py` connects the three special selector paths to both
wrapper models using shared synthetic RAM. It compares instruction projections
with separately compiled C11/C++17 models, tracks call and memory events, and
injects tail-target behavior and caller-saved register effects. It refuses to
claim a normal selector continuation when a saved return address is corrupted.
The native selector callback cannot unwind the C function through ctypes: the
test suppresses later callback effects and reports the error after C returns.

One synthetic stack-reuse witness is notable: the first wrapper's 20-byte
object ends at entry `sp-17`; the later `0x12aa0` wrapper saves its own argument
at `sp-20`, overlapping that object's last word after the first wrapper has
returned. This is not evidence that the object remains live, that this path is
reachable on a device, or that real target callbacks behave as injected. Tail
callee implementations, interrupts, traps, complete register state and actual
hardware are outside this test. Run both `python` and `python -O` on
`experiments/v4160-call-wrapper-12a6e/test_special_composition.py`.
