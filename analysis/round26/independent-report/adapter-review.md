# R26 independent GH/TA adapter review

This supplements the sealed [final-review.md](final-review.md); that document and its receipts were not changed. No product source was changed by this review.

Reviewed source identities:

| File | SHA-256 |
| --- | --- |
| `general_helpers.c` | `c241888c6d7057b9169bd8aaa3533a3d8085ed4308603528d3ece21142e24f70` |
| `general_helpers.h` | `6a9839449a0d97a9a09416a0fdd4f3b1de899b688c817bde5d52c0b79c9f0605` |
| `ram_bridge.c` | `2987d46a0908fd2d09c27835acd04a4af91dcb2d9d6791660fe6d46be7c0133f` |
| `ram_bridge.h` | `5044f263f50403a8b8837398ea70629284a7ad56309b0408d1adaf7e8a6b622d` |
| `dnd_actions.c` | `2bd619f777ee8beab0cf674e293a54dacb8333fa0c3699b954e8ca9fd7cc2cd2` |
| `dnd_actions.h` | `b95d4eb4c6732d549f9038364ba58598aab964765b01f1cfb8c383a916d5ca42` |

Independent [adapter_test.c](adapter/adapter_test.c) compiled with all 16 existing host sources and executed under C11 and C++17. Each language passed **6 groups, 62 checks, 0 failures**. [adapter-receipts.json](adapter-receipts.json) records the full 35-input before/after hash guards, MSVC tool hash and flags, executable identities and stdout digest. These runs used the GH source after the unused `rom` helper was removed; DA source/header stayed at their sealed identities.

The inspected and tested adapters preserve the selected effects:

- `general_helpers.c:99` reads values and actual per-byte knowledge from the single authoritative SRAM object; `:104` writes the supplied value and knowledge bytes without replacing partial knowledge with a full mask. Direct `gh_dispatch(0x9432,2)` with partial allocation result `value=0x20005000, known=0xFFFF0000` first stores that exact scalar at `0x2000BECC`, then halts at the unprovable dereference `0x9488`. Completely unknown zero allocation similarly stores its unknown scalar before the `0x9458` branch boundary. Neither case fabricates a writable pointer.
- `general_helpers.c:108` validates the module's explicit MMIO width argument16, maps it to GH byte width2, and preserves the low16 argument value/knowledge. Direct build/start and stop tests return MMIO state `value=0xA5A4, known=0x00F0`. The ensuing write uses respectively `0xA5A5` or `0xA5A4` and mask `0x00F1`; it does not demand unknown unconsumed bits or declare them known. No real MMIO was accessed.
- `general_helpers.c:121` returns the schedule provider's complete scalar to the shared module. Direct `gh_dispatch(0x13B5C)` retained `value=0xFEDCBA98, known=0x00FF33CC` on the pending/deferred path. A separate direct native-provider TRANSFER at `0x13BD6` retained the preceding timestamp35 at `0x20004158`, the explicit `GH_NATIVE target=0x13160, a0=0` request, the diagnostic boundary VA and address0, and sticky GH TRANSFER with no later provider call.
- `ram_bridge.c:631` selects only pulse-region ROM104/112 or MMIO primitive requests when `external_receive.invoke` is configured. ROM112 becomes `CR_ALLOC`, slot112, target`0x40070`, with its exact size argument; ROM104 becomes `CR_FREE`, slot104, target`0x40068`, preserving a partially known pointer argument. MMIO uses width16 bits, count0, and preserves the request's value/knowledge fields. `:641` calls the selected provider directly and returns its flow/result immediately.
- A complete TA-backed two-pulse build produced exactly four provider requests (allocation, MMIO write, MMIO read, MMIO write). The CR model's operation count and last request remained unchanged, so this path did not invoke the separate CR pulse algorithm. The emitted pulse bytes came from the shared DA body. The independent external-helper fallback trap received no call.
- Both HALT and TRANSFER were injected at TA-mapped free and MMIO-read primitives. Each stopped the remaining suffix, retained the appropriate prefix, and never reached the fallback trap. A free failure preserved the original pointer and counter; an MMIO-read failure preserved allocation, pulse bytes and the completed preceding zero stores. These are synthetic provider rejection checks, not evidence of physical bus behavior.

No unresolved issue was found in these selected adapter contracts. This review does not establish all adapter behavior, any untested primitive, the native report builder0x13160, the physical ROM table, BLE/CAN/MMIO hardware, a linked image, or OTA acceptance. The runtime file was read only as initialized artifact data and remained hash-identical; no original instructions were executed or emulated, and no network or hardware operation occurred. The overall firmware/BIN goal remains incomplete.
