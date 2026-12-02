# R76 validation correction

The first layout and memory stage attempts exited1 at ELF header validation.
The integration renderer had replaced the fixed ELF magic byte70 with the
new memory-undefined count13. Both languages failed before linking. The fixed
header check is restored, and the renderer now changes only the two named
memory-undefined counters and receipt fields. The memory input section count
is also updated from597 to661 for37 new code plus27 admitted readonly groups.
No target body, captured data, platform producer or original artifact changed.

Host checks from the pre-correction phase are retained under
`pre-layout-correction/`; final host checks are rerun against refreshed current
source identities. Earlier PASS receipts are not represented as current.
