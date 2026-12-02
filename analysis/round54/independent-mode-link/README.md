# R54 independent mode/table integration review

This scope checks static code, authored native ELF objects, branch expressions and shared-body bindings. No original or reconstructed target code is executed or emulated. It does not establish physical MCU, ROM ABI, memory allocation, stack sufficiency, hardware behavior, final image or OTA compatibility.

[Static evidence](static-evidence.json) independently compares fresh bounded r2 decoding with the fixed Runtime bytes and unchanged canonical records: eight complete functions, 738 bytes and 254 instructions. The independent inventory contains 30 four-byte JAL edges (26 with rd=ra and four with rd=x0), seven I-form and two S-form PC pairs. The S-form stores at 105EA and 105F2 reference existing state BFB4 with addends -4 and -3. Each LO relocation must name its own HI anchor. Register operands and original instruction widths remain significant.

Only the new table [1A318,1A334) was read as data. Its signed offsets are relative to the table base, with these exact ordinal destinations:

| Ordinal | Signed offset | Destination | Offset within 1291C |
| --- | --- | --- | --- |
| 0 | -31176 | 12950 | 52 |
| 1 | -31134 | 1297A | 94 |
| 2 | -31072 | 129B8 | 156 |
| 3 | -31072 | 129B8 | 156 |
| 4 | -31066 | 129BE | 162 |
| 5 | -31046 | 129D2 | 182 |
| 6 | -31092 | 129A4 | 136 |

All destinations are instruction boundaries inside the complete root, including its cases after the first RET. Duplicate ordinals 2 and 3 are separate retained slots. A relocated table must contain seven independent case-minus-exact-table-base expressions; literal bytes alone retain obsolete addresses. [The code reviewer](review_code.py) and [the table reviewer](review_tables.py) verify actual ELF relocation records rather than assuming a compiler schema.

Eight new strong hidden aliases must share existing section, value, size, FUNC type and bytes: AF18/78B, D0CC/22B, FEE4/18B, 12780/160B, 188F6/258B, 16A38/232B, 9ACE/18B and 1063C/6B. This is an artifact ownership boundary, not proof of an original portable C ABI. Existing 13B5C remains unresolved. References 104AE and 199FC retain unknown content/role; the 110-byte source operand is not read. Parent history records an initial canonical-only 104AE instruction preview. No opaque 1A334 content or individual hash is accessed.

After formal freeze, independent C11/C++17 RV32 builds passed. The [unit receipt](unit-evidence.json) proves 8 bodies and 7 ordinal expressions, 3 public symbols, 18 undefined symbols and 62 relocations. Both units are 6,136 bytes with SHA256 ee742ca68234ae21c6b41e15ef8a278df16d9a573d51b48b2ba63f0530ea3d4e. The [RET-stub RED receipt](red-evidence.json) records actual exit 1 in each language, with eight failed bodies and seven failed table entries each. Every language also rejects 18 authored host-metadata mutations, including wrong destinations, missing SUB, wrong base/section, writable flags and literal terms.

The [24-component platform receipt](platform-evidence.json) independently compiles every component and proves the 8 new hidden aliases. C is 91,396 bytes and C++ is 91,516 bytes. Both contain 51 public and 25 hidden exported functions, 119 undefined symbols, 822 relocations and 441 read-only bytes. Old 239 physical functions, all 256 old FUNC names, 17 old aliases, 413 read-only bytes, vector 82 words/62 references and reset MEPC binding are preserved. Nineteen old raw object hashes are identical; only the four explicitly changed alias containers differ. New totals are 247 physical bodies and 272 FUNC names. Three prior direct references to 105C8 now bind the actual body. The table adds 14 ADD32/SUB32 records while all 30 old table records retain their expressions.

Product producer identity is retained separately from the later delivery phase. [Verification details](verification.md) state actual artifacts and limits. The [static checker](audit_static.py), [native driver](audit_native.py), [platform driver](audit_platform.py) and final receipt retain exact sources, commands, tool hashes, objects and sidecars. The original payload, MCU identity, ROM implementations, physical memory map, stack budget, IRQ concurrency, omitted 13B5C behavior, source contents, final placement and BLE OTA acceptance remain unproved. No final BIN is produced.
