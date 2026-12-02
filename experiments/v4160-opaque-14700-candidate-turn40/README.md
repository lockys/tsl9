# Conditional 0x14700 continuation: static candidate

Pinned full BIN `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` (base 0x8000) and actual source `src/native/receive/ota_dispatch_146e8.inc` (`81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3`). At 0x146fc `ef805fde` decodes JAL x1, 0xd4e0, link 0x14700. The analysis at 0x14700 is conditional on return there; reachability, callee effects, and preservation are not established. x10 is the unknown returned value, and sp+72 is an independent unknown word.

| PC | bytes | instruction |
|---|---|---|
| 14700 | 1375f507 | andi x10,x10,127 |
| 14704 | 93177500 | slli x15,x10,7 |
| 14708 | 2645 | c.lwsp x10,72(sp) |
| 1470a | 7177 | c.lui x14,0xffffc |
| 1470c | 1307f707 | addi x14,x14,127 |
| 14710 | 798d | c.and x10,x14 |
| 14712 | 5d8d | c.or x10,x15 |
| 14714 | aac4 | c.swsp x10,72(sp) |
| 14716 | efb05f97 | jal x1,0x1008a, displacement -18060, link 0x1471a: first transfer, excluded |

`candidate.c` represents only [0x14700,0x14716). It returns all modified registers x10, x14, x15 and writes the sole modified memory word. It does not model the JAL or its x1 link. x14 is 0xffffc07f; x15 is `(return & 127) << 7`; x10 and the word become `(old & 0xffffc07f) | x15`. Other registers and memory remain unchanged in the interval. Assumes successful ordinary aligned access, no MMIO/volatile, concurrency, faults, or intermediate observation; the slot is a valid uint32_t object, not a byte buffer. The input is by value, avoiding aliasing; numeric word interpretation is independent of host endianness. Unsigned wide shifts and explicit casts avoid promotion overflow. CHAR_BIT must equal 8.

`probe.py` decodes actual bytes and checks literal records, flips every actual window bit, and independently hashes all complete inputs before and after even on analysis exceptions. Tests mutate copies of the actual source and candidate and exercise failure paths. CLI always reports global `passed: false` and exits 1; local success is structural evidence only, not C equivalence or execution. No compiler, C execution, simulation, target or hardware used. Run indexed Python with `-m unittest test_probe` and `-O -m unittest test_probe` from this directory.
