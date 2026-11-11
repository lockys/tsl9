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
