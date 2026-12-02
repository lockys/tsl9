# F058 synthetic callback composition (offline)

`f058_callback_composition.py` composes the existing bounded writer/F058 projection and zero-return continuation. `code_from_bin` checks the complete input image SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` and extracts code at base `0x8000`; execution checks the existing per-instruction byte gates. No BIN is modified.

The prefix starts at `0xbd6e`. Its nonzero branch stops at the other external edge `0xf088` without invoking the hook. On the zero branch the prefix stops *before* `0xf098`; the composition decodes its RV32 JAL, checks `rd=ra` and target `0x90b0`, records `0xf098`, and sets `ra=0xf09c`. Only then does it call the explicitly supplied synchronous Python hook. This is an injected synthetic intervention, **not execution or a prediction of the real callee**. The hook may modify registers and shared byte-addressed RAM, and returns `return` or `interrupt`. Only `return` enters `0xf09c`; execution stops before the `0xf0ac` tail. A hook fault also prevents continuation. Its return is an explicit model decision, not inferred from the possibly modified `ra`.

The hook receives `HookState`: `regs`, `mem`, and `access(kind, addr, size, value=0)`. Use `access` for modeled reads/writes: it records attempts at synthetic PC `0x90b0`, honors deny sets and atomically faults for absent/denied bytes. Direct `mem` changes are allowed injections but are not memory events. The hook is trusted arbitrary Python: deny sets apply only to `access` and are neither a security boundary nor a sandbox. Hook register values must remain 32 unsigned RV32 integers on normal return; x0 is normalized after the hook. Events and traces concatenate prefix, JAL, hook accesses, and continuation; hook code itself has no instruction trace. On any hook-raised `Fault`, the live `HookState` registers, RAM and event list are authoritative, including successful operations and a failed `access` attempt; the exception supplies only reason and PC, not snapshots or trace. Thus manually raised faults cannot discard or duplicate committed hook events, and no continuation executes. The model copies initial RAM, wraps addresses and register arithmetic to 32 bits, has no alignment traps, interrupts beyond the hook outcome, executable RAM, device behavior, asynchronous activity, ABI guarantees, or real callee effects. It is a finite projection, not a full RV32 emulator or proof about hardware.

The independent straight-line test oracle checks all 32 registers, RAM, events, and trace, including link/target, hook pollution of `0x2000bf12`, altered stack pointers and overlapping stack/flag bytes, denied accesses, hook faults, interrupted and other-edge paths, image and instruction mutation, and link/continuation/address semantic mutants. These are finite test cases, not exhaustive state-space verification.

Run from this directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest test_f058_callback_composition
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest test_f058_callback_composition
```
