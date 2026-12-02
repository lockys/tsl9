# R51 independent Runtime reset and origin metadata

## Exact source boundary

New original-code reading is only Runtime183FE..18492, half-open,40 instructions/148 bytes. Fixed server V4.1.00 base8000 SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc and canonical82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8 remain unchanged. static-evidence.json independently matches fresh r2 pDj148, original code bytes, all40 canonical rows and the retained parent fresh record. BOOT decoding/compatibility differences belong to the other worker.

No initialized data, lookup/callback table or opaque1A334 contents are read. Whole-file streaming identity digests are not a standalone content digest or data extraction. Native bridge preservation reuses already-sealed R50 code-byte evidence; it does not expand this round's new original-code reading.

## Observed reset arithmetic

| Field | Original operand/result |
|---|---|
|GP pair183FE/18402|20004000|
|SP pair18406/1840A|20010000|
|data load pair1840E/18412|0001A7E0|
|data destination|GP=20004000|
|data end1841A|GP+136=20004088|
|BSS start18432|GP+136=20004088|
|BSS end pair18436/1843A|2000C950|
|vector pair18464/18468|00008038|
|MTVEC value|8038 OR3=803B|
|SystemInit JAL18474|1849E,rd1|
|MEPC pair18478/1847C|00008FE6|
|ROM candidate JAL18484|00040000,rd0|

Unsigned guard1841E skips copying when destination>=end. Otherwise each iteration LW source, SW destination, increments both by4 and repeats while destination<end. Fixed observed bounds are aligned and yield34 word transfers/136 bytes, source range[1A7E0,1A868), destination[20004000,20004088). Arithmetic source containment in the fixed artifact is proved without reading those source bytes.

Unsigned guard1843E skips zeroing when start>=end. Otherwise SWzero at the current pointer, increment4, repeat while pointer<end. Fixed observed BSS[20004088,2000C950) is35016 bytes/8754 words. No actual read/write/loop execution is performed; counts/effects are conditional on the original path running normally with the expected address mapping and no fault.

BC0 is written31, CSR804 is written3, MSTATUS gets CSRS mask1888. These are writes/set, not saved-state restoration. No physical PFIC/interrupt-mode or ROM ABI interpretation is established. SystemInit is only a callee address here; its body is not newly inspected. After MEPC, the transfer is JALx0 to40000, not a normal C call with a new RA. The two MRET instructions18488/1848C and final self-loop18490..18492 remain part of the exact148-byte sequence. Their dynamic reachability depends on external ROM/control flow.

[GP,SP) has numeric size49152 bytes. Initialized spans total35152 bytes, and C950..10000 has numeric gap14000. This is not proof of physical free stack, valid RAM, reserved capacity or a replacement linker allocation.

## Range and origin facts

GP+384=20004180, including its four-byte pointer slot, lies inside observed BSS. The reset would zero it only under normal completion. Low callback pointers RAM20000004/20000008 are outside both observed initialization ranges; this reset gives no initial value or installation proof for them. C91C+52=C950 exactly, so the requested52-byte span fits the BSS right boundary conditionally on a byte-sized service contract; it does not establish an allocated52-byte struct.

origin-evidence.json derives all43 initial native layout/data UND names. It reads only metadata from14 delivered historical oracle files35..50, checks121 relevant PC-relative references, and calculates each symbol base as original_target minus addend modulo32. It independently matches the actual old ELF's43 UND data names using llvm-readelf symbol metadata. Six reset symbols absent from those oracles are filled from the fresh reset arithmetic above.

There are34 RAM-name origins inside observed BSS, three opaque file-backed address origins (19A94,1A76C,1A334), and six reset fields. Point containment does not prove an object's extent, successful initialization, physical mapping or contents. Two duplicate numeric groups are explicit:
- data_end and bss_start both20004088, preserving distinct boundary roles;
- bridge_slots_c790 and config_records both2000C790, from original82E8 and14A5E references.

Replacing the duplicate bridge symbol reference with existing __tsl9_config_records reduces43 names to42. It adds no allocation/alias object and proves no complete structural identity. BFB4's prior addend-4 and other addends are subtracted when deriving origins; treating every referenced address as a new base would be wrong.

## Actual independent host and native checks

The authored x64 host fixture treats the148 code bytes only as input data to the static recognizer. It never calls those bytes, executes RV32 operations, emulates loops or reads target memory. C11 and C++17 each pass5 groups/86 checks; exact host-stub RED yields actual exit1/51 failures, GREEN exit0/zero failures. Checks cover real Runtime fields, half-open bounds, exact data-source endpoint, truncation/extra bytes, malformed load width/unsigned guard/increment/self-loop, unaligned addresses, overflow/inverted ranges, empty-loop declarations, crossings, GP384/C91C52 and low callback slots. This fixture makes no BOOT semantic claim.

Independent target crosscompilation executes no target. Both native RED objects1732B retain all470 historical bridge/framing bytes and strict5 relocations but fail exactly one symbolic target at82E8. GREEN objects1728B use existing config_records; raw original numeric target2000C790, HI23/LO24 own-anchor and all body bytes are unchanged. Parent ld-r standalone units1968B are distinct from these raw compiler objects.

Full21-object C platform75992B/2b764a6b71d31a68d5df59d5d449fb01afc8731b752a114b9542f36b09a61bd4 and C++76112B/ab45d05e101d23e8c8efb377ee209619c9fc88189d35bbecdaa2c93db5d635bc pass independent parsing. All244 old FUNC names/229 physical bodies,15 hidden aliases, readonly353B and vector82/62 remain byte-identical. Twenty of21 raw object SHAs remain exact; only the bridge container changes its symbol. All615 full-platform relocation records are identical after that single C790 name substitution.42 layout/data UND names match the independent corrected origin list;54 total UND are not a remaining-feature count. Reset/IRQ/MEPC bodies remain old bytes, with no physical execution proof.

## Remaining limits

No original/rebuilt target execution or emulation, network, hardware, BLE/CAN/UART/SPI/Flash operation, original initialized payload/table read or protected-body inspection. Host parser passes and relocatable native objects do not prove physical memory/ROM/IRQ/OTA compatibility. Data bytes, callback installation, physical MCU/PCB, V4.1.60, complete replacement versus hybrid, final image linkage and OTA/boot acceptance remain unresolved.

