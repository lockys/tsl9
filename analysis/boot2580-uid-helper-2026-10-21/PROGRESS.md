# Selected BOOT UID helpers: reconstruction and remaining physical gates

This round adds readable C/C++ for builder1C4A and matcher1C82, including their
source-specific stack/register data effects and a thin bridge to the unchanged
BOOT command adapter. The two bodies cover122 bytes/48 original instructions.
The first builder-pointer read precedes part of its frame writes; the second
copy uses live register values before restores, a fresh pointer and a tail return.
Those details are preserved rather than replaced with a preselected UID result.

The comparison length short circuit, incoming-byte-first order, local14-byte
loop, fresh frame restores and actual continuation targets are represented.
The inner builder must report return to1C94; the command bridge requires the
source22AE/22DC continuation. Other known routes leave the selected activation;
unknown routes and unreturned providers do not become a zero/match result.

The source remains candidate BOOT ID2580, SHA256
`650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`.
Its installation on the physical module is unproven. The source package verifies
all122 bytes and48 instructions and rejects24 raw operand modifications.

## Identity geometry is conditional

The two nominal source ranges contain12 distinct addresses:8 bytes at1FFFF7EC,
then6 bytes at1FFFF7E8. Under stable ordinary-copy semantics, output bytes12/13
repeat0/1. The normal BOOT device-info source and original APK buffer slices
provide the separate identity-link evidence. This does not reveal a real UID,
prove the physical ROM ABI or authorize synthesizing packets from a screenshot.
All tests use synthetic symbols/bytes; no actual UID, VIN, MAC or device packet
is produced, requested or transmitted.

## Evidence levels

The initial test build had the expected four unresolved new helper symbols.
Final parent C11/C++17 builds each pass6 groups/817 checks, binding6 model files
and9 original/dependency inputs. Independent model tests each pass8 groups/577
checks. Actual command/helper composition tests each pass13 groups/2226 assertions
and reject two actually compiled scalar-stub countercases. These are separate
source/review/composition scopes. A scalar-only identity stub is not accepted as
evidence of executing the reconstructed matcher.

These are fixed helper/frame-data contracts with explicit memory, copy and return
providers. No opcode interpreter or original RV32/ROM/BIN runs. Providers decide
actual word access, alignment/trap outcomes and whole-copy return behavior.
Retained SP/frame/call effects and a reported target do not establish physical
control transfer. The destination delivery separately records fresh host builds,
copied-file readback and preservation of existing project files.

## Full objective audit

| Requirement | Current evidence | State |
| --- | --- | --- |
| Readable C/C++ necessary functions | Prior functions/sender/command model plus UID algorithm and frame-data effects | Partial |
| Selected UID helper implementation | Raw-bound source, own host tests, independent review and actual command composition | Conditional on explicit providers |
| Original resident copy implementation/ABI | Loaded slot targets and requests, no verified physical resident provider | Unproven |
| Actual hardware, root and installed BOOT | Candidate files and bounded static source | Unproven |
| Memory/stack/IRQ compatibility | Source-derived frame data, no actual mappings or hardware ABI evidence | Unproven |
| Complete application/metadata/transport behavior | Existing partial contracts; physical persistence and full OTA composition missing | Partial |
| BIN installable via original BLE OTA | No physical acceptance/run evidence | Not achieved |

The prior76,800-byte source-identical ID2966 offline BIN remains unchanged and
NOT-FLASH-VALIDATED. More host tests cannot substitute for actual hardware,
resident, IRQ, Flash and end-to-end OTA evidence. No new native BIN is claimed.
