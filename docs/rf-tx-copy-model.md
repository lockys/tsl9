# Conditional RF transmit copy model

This isolated data model is adapted from commit `44049b08`. It models only
normal completion of the selected V1.31 RF transmit prefix stores and forward
copy, including overlapping memory and a potentially self-overwriting pointer.
Memory is supplied by the caller; it does not access a device or firmware.

The tests use synthetic memory and do not establish that a particular ROM
implements this model. They do not cover guards, MMIO, interrupts, exceptions,
or subsequent calls. No original instruction bytes or third-party SDK are
included. The input is snapshotted with `dict(memory)` and all required bytes
are validated before stores; even unrelated mapping entries may be read. Thus
mapping access side effects, fault ordering, partial writes, and a hardware
byte-access trace are **not** modeled. Use a side-effect-free synthetic mapping.
The caller's mapping is not mutated. The generated overlap tests compare the
final snapshot with a sequential byte-copy oracle, not hardware. Run from the
repository root:

```sh
python -m unittest discover -s tests -p 'test_rf_tx_copy*.py'
```

## Separate synthetic fault-prefix composition

`scripts/rf_tx_copy_fault_prefix.py` is a separate, finite thought experiment:
all supplied byte-map entries and u32 arguments are validated before execution;
missing addresses then stop the synthetic sequence at the first load or store.
Prefix stores precede byte-at-a-time forward loads and stores, so overlap can
propagate overwritten values. The result contains the private memory snapshot,
ordered completed stores, first absent access, next copy offset, and last
successful copy-load byte (including when its corresponding store faults).
For normal completion it can be compared with `tx_copy`; the original snapshot
model still rejects missing bytes before any stores and has not changed.

This is an explicitly chosen map/register-state composition, **not** evidence
of target fault behavior, instruction-level register state, bus atomicity,
MMIO, traps, interrupts, or real exception recovery. It does not load or reload
the pointer word, model helper side effects, or claim a hardware access trace.
Invalid map entries and invalid or wrapping arguments are pre-execution errors,
not modeled faults. No caller mapping is mutated.
