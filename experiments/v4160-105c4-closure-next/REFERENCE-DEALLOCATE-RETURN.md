# Synthetic deallocate helper return

This offline model extends `reference_deallocate_tail.py`. It snapshots the carrier as immutable bytes and retains `reference_40068.inspect`'s complete fixed identity and byte ledger checks, plus independent instruction fetch guards. It does not modify the carrier or invoke a device or real helper.

At the 0x431fc stop it decodes `e78080f1` as JALR ra, -232(ra), computes `(old_ra - 232) & 0xfffffffe`, then writes link 0x43200 to ra. The callback `helper(registers, memory, events, target)` receives the same mutable synthetic state and can change registers, mapped bytes, and event list. It must explicitly return `True` (synthetic return to 0x43200) or `False` (no return; stop at target). A callback exception propagates. No claim is made about the real helper, its return, or its ABI.

After a synthetic return, 0x43200 sets a0 to zero, 0x43202 stores live s1 at live s0+0x20c, and 0x43206 branches to the epilogue. Loads of ra, s0 and s1 use live sp in instruction order, then sp advances by 16; execution stops before the RET at 0x431e2. Helper-modified a0 and ra are permitted but these instructions overwrite them. Reads and writes use one byte-addressed RAM with 32-bit wrap and ordered events; each word requires all bytes mapped. Aliasing therefore affects subsequent loads. Missing or invalid memory and unsupported instructions fail closed. This synthetic model makes no claim about hardware alignment or exceptions.

Run from this directory: `python -m unittest test_reference_deallocate_return` and `python -O -m unittest test_reference_deallocate_return`.
