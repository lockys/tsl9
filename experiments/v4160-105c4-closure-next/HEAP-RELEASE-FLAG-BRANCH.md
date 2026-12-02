# Release flag branch (offline, conditional)

The reference evidence and immutable 212-byte heap ledger identify `0x20000156: 2167` (`lui a4,0x8`), `0x20000158: 0507` (`addi a4,a4,1`) and `0x2000015a: 6319e600` (`bne a2,a4,0x2000016c`). The three instructions are executed after the existing actual-entry chain reaches `0x20000156`; the branch itself is executed, then the model stops **before** `0x2000015e` for equality or `0x2000016c` for inequality. No instructions at either destination are executed. The instruction count follows the reached path, not a guessed step budget.

The model requires **a0 != 0**. With a0 = 0 it executes the common entry prefix through `0x2000011c`, including the synthetic port read and zero write, then raises `ValueError` at `0x20000120` before executing the branch or restoring the port; prior effects remain committed. This is not a model of the null return path.

The inherited chain explores at most one list iteration. Paths that do not reach the flag branch can stop before the return at `0x20000126`, before the next loop comparison at `0x2000013c`, or before the tail at `0x200001d8`; these stops are not full execution of those paths.

The preceding halfword load at `0x20000154` is interpreted solely under the Xwchc hypothesis. Its 16-bit result equals `0x8001` only on the fallthrough path. Tests include `0x8000`, `0x8001`, `0x8002`, zero and `0xffff`, full register/trace/event and memory comparisons, every new instruction byte changed with a recomputed heap digest, genuine earlier exits, and an unmapped halfword fault. The prior chain retains its synthetic memory, alias and fault behavior and identity/ledger checks; no physical MMIO is accessed. Mapping to installed firmware and physical Xwchc support remain unproved; this is not device execution or proof of hardware behavior.

From this directory run:

```
python -m unittest test_heap_release_flag_branch
python -O -m unittest test_heap_release_flag_branch
```
