# V4.1.60 opaque slot: bounded symbolic register contract

Offline only. Run `python -B experiments/v4160-opaque-slot-register-contract-turn23/test_check.py` and repeat with `-O`; run `check.py` in each mode to see the receipt. Both checker invocations deliberately print `overall: false` and exit 1. Tests mutate every bit of every real instruction in memory, independently exercising the window checker as well as the entire-image digest; no BIN or older file is modified. The checker reads and SHA-256 hashes the complete BIN before and after analysis.

The pinned `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` has length 0x12c00 and SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Assuming base 0x8000, its range is [0x8000,0x1ac00); the slot [0x4004c,0x40050) is outside that range. No installed slot contents are acquired. `src/native/receive/state_access.c`, `tsl9_feature_external_82a8`, is a local reconstruction/source marker, not independent evidence or a proven code/data boundary. Assuming 0x82a8 is an instruction boundary and the following bytes are RV32/RVC code, the manual field interpretation is:

| PC | bytes | symbolic transfer |
|---|---|---|
|82a8|b7070400|lui a5,0x40: a5=0x40000|
|82ac|03a3c704|lw t1,76(a5): t1=word[0x4004c], unknown|
|82b0|b147|c.li a5,12|
|82b2|b385f502|mul a1,a1,a5: low 32 bits of entry_a1*12|
|82b6|97470020|auipc a5,0x20004: a5=0x2000c2b6|
|82ba|938727f0|addi a5,a5,-254: a5=0x2000c1b8|
|82be|3287|c.mv a4,a2: save entry_a2|
|82c0|3146|c.li a2,12|
|82c2|ae97|c.add a5,a1: record=(0x2000c1b8+12*entry_a1) mod 2^32|
|82c4|01c5|c.beqz a0,0x82cc|
|82c6|be85|c.mv a1,a5 (nonzero path)|
|82c8|3a85|c.mv a0,a4 (nonzero path)|
|82ca|0283|c.jr t1: quadrant 2, funct4=8, rs1=x6, rs2=0; equivalent `jalr x0,0(x6)`, target loaded word with bit 0 cleared|
|82cc|ba85|c.mv a1,a4 (zero path)|
|82ce|3e85|c.mv a0,a5 (zero path)|
|82d0|edbf|c.j 0x82ca (zero path joins transfer)|

Thus **conditional on entry_a0 != 0, entry_a1 == 5 and entry_a2 == entry_sp+36**, the symbolic tail-transfer inputs are a0=entry_sp+36, a1=0x2000c1f4, a2=12. These are explicit entry assumptions, not a claim about any caller. For entry_a0==0, the first two arguments swap roles. Neither path writes sp or ra; the decoded C.JR writes x0, not ra. This only establishes an unchanged incoming RA across this assumed window if the decoded path reaches the transfer; it does not prove a valid return or execution. No target, hardware, compiler, simulation or external tool is used. External function, target, provenance and safety remain unknown.
