# Reference deallocate: bounded synthetic prefix

`reference_deallocate_prefix.py` first snapshots the carrier with `bytes(raw)` and calls `reference_40068.inspect` on that snapshot for the complete reference carrier identity, slot and ledger. Instruction fetches use the same snapshot. It then fetches and checks each instruction against an independent address-specific allowlist and executes only `[0x431ba, 0x431d2)` (24 bytes); `0x431d2` is the stop PC, not an executed branch. This is a hand-written instruction-specific model, not a general decoder, hardware execution, ABI proof, or evidence of installed ROM.

The input registers and shared byte-addressed memory are copied. Word accesses require all four mapped bytes, wrap each address modulo 2^32, and use little endian. Stores and loads emit ordered `(kind, address, size, value)` events; FENCE.I emits `('fence.i',)` without claiming hardware effects. Missing mapped bytes and carrier identity or instruction validation failures raise `ValueError`, without returning partial state. The model does not itself mutate inputs. Invalid argument types have no general exception-type guarantee. The map is synthetic, with no alignment, access permission, MMIO side-effect or device model.

Tests cover complete output register/memory/event state for ordinary, saved-ra/MMIO alias, and wrapping stacks; unmapped accesses; carrier mutation during register iteration and rejection on reuse; invalid parameters; and a prefix mutation with a replaced expected carrier digest, including a changed inspector ledger to exercise the independent allowlist. Run from this directory:

```text
python -B -m unittest -v test_reference_deallocate_prefix
python -B -O -m unittest -v test_reference_deallocate_prefix
```

No C projection, compiler, device interaction, or execution beyond the prefix is involved.
