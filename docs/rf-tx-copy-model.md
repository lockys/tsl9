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

### Synthetic audit and deterministic oracle

The fault composition accepts `p` already loaded: it does not read the pointer
word. The normal reference's `tx_copy_from_word` loads it before either header
store and reloads only after normal copy completion. Therefore pointer-word
aliasing changes the later reload, not the address used for the current copy;
the fault model makes no claim about a reload following a fault.

The two header byte stores are ordered before the helper's forward byte loads
and stores. A missing header, source, or destination byte stops at that access;
completed stores survive, and a failed destination store retains the just-loaded
byte in the synthetic register. The normal reference instead preflights all
required bytes and returns no partial state on missing input. Both reject
wrapping ranges before execution, including an invalid `p + 2`; ending exactly
at 2^32 is allowed for a nonempty range. This bounded policy is a model choice,
not a prediction of hardware wrap or traps.

`tests/test_rf_tx_fault_oracle.py` uses a separate event schedule to compare
whole memory, ordered stores, first fault, offset and register across each missing
header/source/destination byte, overlapping ranges, pointer aliases, zero length
and upper bounds. Successful cases also compare with the normal reference. No
fault-model discrepancy was established by this synthetic audit. These cases do
not establish device fault behavior or hardware accessibility.
