# Synthetic resumable handoff

This is an offline **candidate mapping**, not evidence of physical-device execution, entry reachability, or uninterrupted CPU execution. It starts only with a `heap_release_multi_join.Machine` already stopped at `0x2000018c`, and stops before executing either `0x20000198` or `0x200001ae`. No device is contacted.

```python
source.run(heap, budget)             # until 0x2000018c
continuation = Machine(source)       # heap_release_resume_handoff.Machine
continuation.run(heap, budget)       # repeat after budget stop or repaired fault
```

The adapter and source share the same 32-register list, checked memory object (and underlying backend), PC, reason, and complete retired-instruction trace. Backend events remain in that backend, including failed attempts. Handoff consumes the source's one-shot handoff marker; do not run the original executor or mutate its state concurrently with the adapter. Callers must not assign wrapper attributes that shadow delegated state (such as `pc`, `regs`, `memory`, `trace`, or `reason`), nor alter the wrapper's `source` or guard. This is an in-process contract, not an authenticated checkpoint or protection against caller mutation.

Each `run` accepts a nonnegative integer instruction budget, exactly as multi_join does. Budgets count retired instructions, including branches; callers managing one total across the handoff subtract the change in trace length after each run. Faulting attempts do not retire and do not consume that instruction's budget. Zero budget stops before the current instruction. Every run rechecks the immutable complete candidate identity, inherited validation, and an independent three-instruction byte ledger. A synchronous callback that reenters the same adapter's `run` is rejected with `ValueError`; the guard is cleared on success or any exception. This is not a concurrency or source-executor lock.

`0x18c` commits LUI, `0x190` reads four aligned little-endian bytes at `x10+400`, and `0x194` branches on `x10 == x15`. A backend exception, short read, or long read leaves PC at `0x190`, x10 at the LUI value, and the trace without the load. Exceptions propagate; repair the backend and call `run` again. The load is retried, not the LUI or any earlier store. Backend events and side effects that occur before failure are *not* rolled back: retries may therefore see changed data and add another read event. There is no promise of atomicity for an arbitrary backend.

The tests use a fixed independent trace, events, register values, and store results, and also compare normal execution with `prev_branch`. They exercise all continuation budget boundaries and both destinations, failure/retry with backend mutation, identity mutations flipping only the least significant bit of each byte in turn, and separately bypass the identity guard to exercise each instruction pin. Run from this directory with `python -m unittest test_heap_release_resume_handoff` and repeat with `python -O -m unittest test_heap_release_resume_handoff`.
