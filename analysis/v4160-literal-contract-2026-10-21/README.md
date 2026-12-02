# Native literal contract closure

This round closes one **data storage/identity contract** in the actual original
ID2966 C/C++ native integration. The formerly unresolved
`__tsl9v4160_address_1ab1c` now names a real 22-byte read-only object compiled
from `src/version_literal_native.c`, placed at the exact original interval
`[0x1AB1C,0x1AB32)`. No existing allocation covered this interval, so no alias,
ABS symbol, repeated payload or filler was used.

The independent original-caller proof is in `independent-literal/`. It binds
the original literal bytes, the sole current HI/own-LOW reference, `a2=21`,
the adjacent storage boundaries and the bounded raw-reference scan. The new
object's size describes reconstructed storage; it does not assert the unknown
original C object size or the resident's maximum read extent.

The new native verifier preserves and reruns the unchanged prior complete gate
before extending it. It verifies C11 and C++17 real objects and witnesses:

- 641 nonempty allocations; the previous 640 section bodies and attributes
  remain unchanged.
- 8107 semantic RELA occurrences retained.
- Code remains 70764 bytes; RO grows from 3708 to 3730 bytes.
- Captured source bytes increase from 74472 to 74494; 2306 original bytes remain
  uncaptured in this integration.
- The canonical undefined set changes from 31 to precisely the prior set
  minus this one data name: **30 remain unresolved**.
- The strict final link fails on those remaining contracts. The explicitly
  named numeric-address witness is an inspection artifact, not firmware.

`callback-frontier/` independently checks the smallest of several remaining
callback candidates. Captured local bodies alone do not prove the resident's
record reads, dispatch arguments, buffer extents or interrupt context. In
particular, the local UID-copy helper at `0x18F56` does not receive the callback
configuration record and is not evidence of resident callback dispatch.

`native-stage-review/` records independent review of the actual new objects,
source bytes, provider metadata, relocation occurrences, strict link result
and remaining dependency set.

No original or reconstructed firmware is executed or emulated; no hardware,
BLE, UART, CAN, Flash or vendor API is accessed. Installed ROM identity,
memory/IRQ behavior, the external resident entry and Bluetooth OTA acceptance
remain open requirements. This round produces no flashable BIN and does not
publish new files to GitHub or Drive.

When present, `destination-verification.json` records create-only local
delivery to `re-tsl9`, preservation of existing files and a fresh full native
verification from that destination.
