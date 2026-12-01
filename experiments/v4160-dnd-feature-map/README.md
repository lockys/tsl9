# DND (免打擾) feature — consolidated readable interface

Capstone reading aid for the fully reconstructed TSL9 **免打擾 / Do Not Disturb** feature. It
names the DND state fields and the request-code enum, and maps every part of the feature to its
separately-verified reconstruction slice.

`dnd_feature.c` builds as both C11 and C++17 (freestanding rv32imac), verified this turn.

## DND state (named)
`g_dnd_gate [gp+172]`, `g_dnd_blocked [gp+174]`, `g_dnd_value [gp+178]`,
`g_dnd_count [gp+179]`, `g_dnd_branch [gp+180]`, `g_dnd_pending [0x2000BF0C]`.

## Verified slices
| Firmware | Role | Slice (rv.py cases) |
|---|---|---|
| 0xA204 | complete handler | v4160-dnd-handler-a204-readable (120k) |
| 0xA234 | branch class = {0:0,1:1,2:toggle,3:3}[conn[4]>>6] | v4160-dnd-conn-class-readable (20k) |
| 0xA254 | value = {0:0,1:1,2:keep,3:random}[conn[9]&3] | v4160-dnd-value-subclass-readable (30k) |
| 0xA26E | request selector {1,3,9,10,11,12} → latch 0xB6EA | v4160-dnd-request-select-readable (40k) |
| 0xA2EA | entry wrapper dnd_handler_a204(1) | this file |

Related prior verified DND machinery: 0xA2EE event, 0xA38E select, 0xA3CC poll/retry,
0xA4EE orchestrator, 0xA476 code classifier.

## Note
TSL9 module-internal DND, grounded in the firmware + the project DND model — **not** a decoded
Tesla CAN-bus signal. The groundable Tesla-vehicle correspondence (B0 speed/gear/SoC) is named
in `v4160-tesla-vehicle-signals-readable`. Offline static analysis only.
