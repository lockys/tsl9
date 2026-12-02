# Synthetic post-call dispatch continuation

Offline finite RV32 projection for the fixed V4.1.60 decoded BIN (base `0x8000`, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`). `model.py` snapshots the image as immutable bytes at entry, validates the entire snapshot and every selected original instruction, then decodes only those instructions. `projection.c` independently expresses the selected effects algebraically; `bridge.py` likewise snapshots and validates the image before invoking it. Direct C entry points do not validate the image and must not be used without that wrapper.

Starting at `0x14bb2` or `0x14c78`, the model executes the JAL and invokes a synthetic provider `(registers, memory, target)`. Only an explicitly returned PC equal to the original JAL link continues; provider RA is not used as a substitute. The corresponding `c.j` reaches `0x14bfa`, and the model executes the parameter setup and JAL to `0x9124`, stopping at its call boundary with link `0x14c0e`. It does not simulate that callee or a return from it. Other PCs and `None` stop immediately. Provider exceptions propagate with all prior mutations retained. Registers must be 32 unsigned 32-bit integers with x0 zero both before and after a successful callback; invalid provider state is rejected, not silently repaired. Memory is an opaque shared, caller-owned object: the modeled instructions never read or write it. Arithmetic in the decoded instructions wraps at 32 bits.

`test_model.py` uses a separate straight-line exact oracle, compares all registers, memory and ordered call/return events, checks all selected byte mutations plus a mutation elsewhere, tests exceptions, x0, arbitrary provider state, in-place memory mutation, wraparound values and non-return PCs, and compiles four deliberate negative-control mutants. It tests the C projection as optimized C11 and C++17.

Run from this directory with Python 3 and a host compiler installed (on Windows the test uses the VS 2022 BuildTools `vcvars64.bat` path):

```
python -B test_model.py
python -B -O test_model.py
```

Temporary build products are created under this directory and removed by the test; set TEMP/TMP/TMPDIR here too if the compiler may use them. These tests do not establish actual reachability, callee behavior, ABI preservation, hardware exceptions, real RAM semantics, or whole-firmware equivalence. The fixed instruction bytes and synthetic provider are the scope, not a claim about actual indirect-provider behavior.
