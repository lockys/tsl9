# Bounded data recovery and current native frontier

This round recovers ten read-only views from the original ID2966 source.
Seven definitions close data storage/identity contracts, while the three
sequence carriers deliberately retain their original unresolved pointers.

| Proof | Finite recovery | Remaining limit |
| --- | --- | --- |
| `ble-local-data/` | 13B at 19DEC, exactly three length-prefixed AD records | Other records and opaque callee ABIs remain open |
| `conditional-data/` | Five original NUL-ended literals, 9/7/11/3/10B | Caller comparison counts exclude NUL; no resident read-bound proof |
| `tail-review/` and `tail-data/` | Original 5B literal at 1A69C, with requested a2=4 | Nominal4004C assumes a preceding opaque call preserves s1; no claim about actual callee or purpose |
| `parameter-data/` | Three private U16 sequence views, 34/34/106B | No alias or canonical closure; asynchronous state/lifetime unknown |
| `native-stage-review/` | Independent review of actual merged objects and numeric witnesses | Static artifact evidence is not hardware or OTA evidence |

The new native stage checks 651 actual allocations and 8107 RELA occurrences.
All prior 641 storage sections and symbol roles are preserved. Code is 70764B,
RO is 3962B and the true undefined set is exactly the prior30 minus the seven
data names: **23 remain unresolved**. The strict final link must still reject
those dependencies. C/C++ numeric-address witnesses are inspection artifacts,
not rebuilt firmware.

Two further table reads remain explicitly unbounded at their first local
sample: `GP+370` selects up to1024B from1AAE8 and `GP+176` selects up to512B
from1AB48. These domains extend744B/328B past the captured source end.
The later modulo7 store cannot retroactively bound the first sample. No guard,
clamp, missing byte or global initialization invariant was invented.

The original ROM entry, callback dispatch contracts, RAM/IRQ behavior and
physical hardware compatibility remain unproved. No original or reconstructed
firmware is executed/emulated, no BLE/CAN/UART/Flash access occurs, and nothing
is automatically published to GitHub or Drive.

When present, `destination-verification.json` binds the guarded create-only
delivery and a fresh complete native verification in `re-tsl9`.
