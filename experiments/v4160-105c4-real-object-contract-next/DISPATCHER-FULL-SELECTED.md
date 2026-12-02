# Full selected diagnostic with direct dispatcher objects

`dispatcher_full_selected.py` co-links the selected aggregate ET_REL, the
reference-derived four-byte default provider, and all 85 actual dispatcher
ET_REL objects for C and C++, comparing baseline and 0x105c4 candidate. Its
6,364 contiguous output sections span `[0x8000, 0x1ac00)` and all 76,800
selected bytes match the pinned reference BIN; type, flags, address, size and
contents also match between baseline and candidate. This uses `BIN offset =
address - 0x8000`. Selected inputs include existing opaque/assembly content:
**this is not 100% C recovery**.

73 named references bind to sections at their expected addresses, of which
8 are existing aggregate definitions (not overridden by linker-script aliases).
The other 65 are address-derived aliases; their section ownership alone does
not prove semantic identity or ABI. The sole remaining numeric witness is the
resident base `0x40000`. Removing it produces exactly the expected undefined
symbol in the combined link. The experiment rejects duplicate global definitions,
checks alias address and section index, and detects both a missing dispatcher
object and an actual object-byte mutation in each baseline/candidate graph.
Changing section-backed aliases by two bytes also changes linked dispatcher
bytes: `tsl9_dispatch27_reject_1491a` changes `.tsl9_ota_dispatch27`, while
`tsl9_dispatch_provider_13ba6` changes `.tsl9_ota_dispatch`. This holds for
both language profiles and both aggregate variants. It establishes sensitivity
to these two relocations, not correctness of all other alias targets. Previous
selected checks validate caller relocation pairs.

Both diagnostic ELFs lack `PT_LOAD`; they are neither flashable nor an actual
runtime execution. The default's four bytes are copied from the same BIN,
local-offset branches can cross fragment boundaries without symbolic target
ownership, the aggregate baseline provenance is trusted, and compiler/include
transitive dependencies are not completely pinned. No installed ROM, provider
ABI, real-device behavior, or full source reconstruction is established.
The script intentionally reports `passed: false` and exits nonzero.
