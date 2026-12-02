# Candidate deallocate: narrow offline evidence, not a model

This note is a deliberately narrower result than the requested C/Python differential model. No such model or differential/mutant tests were completed; in particular, the interaction of arbitrary synthetic stack aliases with instruction-ordered memory accesses has not been independently implemented and validated. Treating three abstract input cases as a complete model would silently lose those interactions. No C or Python model files are supplied as placeholders.

## Identity and scope

`reference_40068.py` checks the V1.31 reference candidate carrier length `0x2ea66`, SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`, slot `0x40068`, and the complete 78-byte instruction ledger `[0x431ba,0x43208)`. This is a reference candidate, not evidence of the installed device's ROM or ABI. The existing inspector's structural-only function is not an identity check.

An independent local `rasm2` disassembly of the concatenated ledger agrees on the following instruction ordering. Relative disassembly offsets were mapped back to the ledger addresses; this is static decoding, not execution:

* At entry, `sp -= 16`; stores save old `s0`, old `s1`, and `ra` at new `sp+8`, `sp+4`, and `sp+12`, in that order. `s0` becomes `0x40024000` before the `ra` store.
* `s1 = lw [0x4002420c]`; then `sw zero` to that same address; then `FENCE.I`. Hardware effects of this address and instruction are not established here.
* If incoming `a0 == 0`, the body writes `s1` back to `0x4002420c`, sets `a0=5`, and takes the common epilogue.
* Otherwise `lbu a4,[a0-2]` and `a5=255`; if unequal, the body writes `s1` back, sets `a0=4`, and takes the common epilogue. If equal, `auipc ra` at `0x431f8` prepares the external call target `0x20000110`; the call instruction is at `0x431fc`. The requested model must stop before that helper, without assuming its effects or later return.
* On either local-return path, the epilogue loads `ra`, `s0`, `s1` in that order from the current stack bytes, adds 16 to `sp`, and executes `ret`. Values restored need not equal the incoming registers when the mapped regions alias.

## Alias obligations for a future model

A correct synthetic memory map must resolve accesses by address, not by separate independent stack, payload and MMIO variables. For example, if initial `sp=0x40024210`, the `ra` save targets `0x4002420c` before the subsequent word load there. On a successful unified synthetic mapping that load therefore observes the just-saved `ra`, not a preselected MMIO input. The zero store can in turn change bytes subsequently read by `lbu`, or bytes loaded in the epilogue. Likewise, a nonzero `a0` may point such that `a0-2` is a byte of a saved stack word. These examples state address and ordering consequences only; no actual device memory behavior is implied. A faithful model must define mapped-byte validity, little-endian accesses, 32-bit address arithmetic, exact register state and stop semantics, and test write-before-read aliases without substituting host pointers.

## Reproduction and limits

From this directory, the existing checks were run offline:

```text
python -B reference_40068.py
python -B -O -m unittest -v test_reference_40068
```

The inspector returned slot `0x431ba`, edges `0x431e4, 0x431f8, 0x431da, 0x431da`, local return `0x431e2`, and helper target `0x20000110`; all three existing tests passed under `-O`. Those tests check identity and selected structural mutations, not C/Python behavioral equivalence, exhaustive byte mutations, or mutation with a replaced expected hash. The ledger was also decoded locally with indexed `C:\Users\locky\Tools\radare2\bin\rasm2.exe` using `-a riscv -b 32 -d` and the 78 concatenated bytes from `ROWS`. No hardware was contacted, no target instructions executed, and no original BIN or existing file changed.
