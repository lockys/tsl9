# ID2966 direct frontier: bounded static inventory

78 entries; 78 actual reachable-byte storage groups. No native source was generated. Baseline: 53 allocations. Source SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.

Independent contiguous group candidates: 61. These are bounded code-capture candidates, not completed C functions or target readiness.

| Priority entry | Span | Reachable / holes | Supported + r2 | Baseline overlap | External domain edge |
|---|---|---|---|---|---|
| `18E1C` | `18E1C..18E86` | 106 / 0 B | True | False | none |
| `1904A` | `1904A..19076` | 44 / 0 B | True | False | none |
| `19124` | `19124..19142` | 30 / 0 B | True | False | none |
| `19142` | `19142..19160` | 30 / 0 B | True | False | none |
| `19160` | `19160..1917E` | 30 / 0 B | True | False | none |
| `1917E` | `1917E..1919C` | 30 / 0 B | True | False | none |
| `196C4` | `196C4..1971E` | 90 / 0 B | True | False | none |
| `1971E` | `1971E..1973C` | 30 / 0 B | True | False | none |
| `199E2` | `199E2..19B16` | 308 / 0 B | True | False | none |
| `19B16` | `19B16..19B56` | 64 / 0 B | True | False | none |

The 78 bounded captured views have no pairwise byte/span overlap and no baseline reachable-byte overlap. Total unique captured reachable bytes: 5426. No unsupported instruction, r2 mismatch, or budget cutoff was observed.

Non-standalone entries:

| Entry | Span bytes | Hole bytes | External domain targets |
|---|---:|---:|---|
| `8520` | 168 | 62 | none |
| `9454` | 154 | 0 | `93AA` |
| `A2EE` | 142 | 0 | `9124`,`10816` |
| `C776` | 34 | 0 | `C6A8` |
| `12ABE` | 18 | 0 | `128FE`,`16CC4` |
| `12B24` | 94 | 34 | none |
| `12E86` | 96 | 0 | `12E54` |
| `12F18` | 48 | 0 | `12EE6` |
| `12F7A` | 216 | 0 | `12F48` |
| `13084` | 82 | 0 | `13052` |
| `13108` | 48 | 0 | `130D6` |
| `1316A` | 88 | 0 | `13138` |
| `13D48` | 140 | 0 | `9124`,`13346` |
| `14D2E` | 1912 | 1864 | `1074C` |
| `16B0A` | 70 | 0 | `16A30` |
| `17344` | 94 | 0 | `1061C` |
| `1787C` | 124 | 0 | `17666` |

Candidate independent contiguous groups (one entry per group): `81AA`, `820C`, `829E`, `82D2`, `8B6E`, `907A`, `90B0`, `9124`, `937E`, `9A24`, `9AF0`, `9B36`, `9E5C`, `9E84`, `A37C`, `AA18`, `B0BA`, `B0FC`, `B242`, `B5E0`, `C3BE`, `C67A`, `C798`, `CEAA`, `D0EE`, `D196`, `D272`, `D4F4`, `D68A`, `D75A`, `E0A4`, `F0B0`, `F84A`, `FA50`, `FB0C`, `FF44`, `10032`, `10158`, `10276`, `10C1E`, `12506`, `12A08`, `16DD4`, `16E88`, `171DE`, `1753A`, `175E8`, `1798A`, `17B92`, `18604`, `18AB0`, `18E1C`, `1904A`, `19124`, `19142`, `19160`, `1917E`, `196C4`, `1971E`, `199E2`, `19B16`.

`shared_tail_edge_resolution` explicitly checks every external-domain target against the other 77 instruction sets and current allocations. An edge to an unexamined target remains unknown; a matching target owner permits an address view only, without duplicating physical bytes.

`inventory.json` contains all instruction bits, hashes per span/reachable range, exact holes, direct/indirect dependencies, return sites, unsupported/decode limits, pairwise shared instruction/range evidence, and candidate groups. Do not cut at the first RET. Calls are not recursively captured; their assumed return only identifies continuation.

Scope: per-entry entry..entry+4096 and 2048 instructions; raw decoder cross-checked against read-only r2. Backward edges outside the entry domain remain explicit unknown local-domain obligations. Actual shared-byte groups must allocate each original byte once; disjoint hole bytes are not padding providers. Existing-overlap entries need a true section-relative view or a revised shared capture, never duplicate storage.

Recompute using `python inventory-frontier.py`. Only this inventory directory is written. No target execution, emulation, network, hardware, native component, BIN, or readiness claim.
