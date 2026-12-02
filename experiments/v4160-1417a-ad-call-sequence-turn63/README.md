# AD 0x1417a–0x141ac: conditional call-event candidate

Prior work: turn61 covers the AD/AE dispatch prefix and stops at AD 0x1417a; turn62 covers the AE successor after 0x92f2 returns zero. `tsl9-ota-ad-source` already integrates original-PC assembly, not this unintegrated ISO C event interface. AE calls 90b0, 81aa, optionally 9ef0 **and e20c**, then 13f66 with 0xae and a2=1. AD calls 92f2 first, exits on nonzero, otherwise 90b0, 81aa, optionally 9ef0, then 1400c with 0xad; no e20c is in this AD interval.

Pinned `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, base 0x8000, length 76800, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The decoder independently checks actual bytes and fields at every PC:

| PC | bytes (little endian) | decoded field/effect |
|---|---|---|
|1417a|93 f5 f6 0f|andi a1,a3,255|
|1417e|32 85|c.mv a0,a2|
|14180|ef 50 2f 97|jal ra,92f2; link 14184|
|14184|e3 1a 05 f0|bne a0,zero,14098; zero falls through|
|14188|17 05 00 00|auipc a0,0|
|1418c|13 05 05 e0|addi a0,a0,-512: 13f88|
|14190|ef 40 1f f2|jal ra,90b0; link 14194|
|14194|ef 40 6f 81|jal ra,81aa; link 14198|
|14198|01 c5|c.beqz a0,141a0; nonzero falls through|
|1419a|01 45|c.li a0,0|
|1419c|ef 50 5f d5|jal ra,9ef0; link 141a0|
|141a0|93 05 d0 0a|addi a1,zero,173|
|141a4|26 85|c.mv a0,s1|
|141a6|ef f0 7f e6|jal ra,1400c; link 141aa|
|141aa|fd b5|c.j 14098|

No condition flags are modeled: these are register comparisons. Entry assumes AD dispatch and supplies full 32-bit entry a2, a3, and s1. `next` reports calls without executing them. Feed returned a0 at phase 1 from 92f2 and at phase 3 from 81aa; all advance operations after an event are conditional on that external call returning. 81aa's a0 is an external observation with no assumed provenance or fixed value. Other callee effects, register values, memory, faults, and return behavior are unknown. In particular the later a0=s1 event is conditional on s1 surviving all intervening calls (and execution reaching it); preservation is an explicit calling-convention/environment assumption, not proven here. Unknown argument placeholders have known=0. A zero target is a sentinel, not a call; nonzero 92f2 and the final jump both leave the modeled interval at 14098. Valid state, sequential use, and no interference are assumed. No claim of machine or C semantic equivalence is made.

The verifier pins the entire BIN, directly decodes fields and PC-relative targets, and mutates each instruction in memory before invoking the raw decoder without identity checking. The independent candidate guards enforce an exact byte-content pin and a closed token sequence (allowing whitespace and comments); neither is a semantic proof. Branch, operand and stage mutations are checked directly against the structural guard, including with a hypothetically updated byte pin. C translation phase-2 LF/CRLF line splices are rejected before other checks, including inside comments. Pre/post snapshots cover every input on success and caught failures; they are not atomic. Global `passed` is always false and verifier exit is always 1; `local_checks_passed` is separate. Tests use the indexed Python with `-B` and `-OB`; no C/ISA execution, simulation, compiler, hardware, or integration is involved.
