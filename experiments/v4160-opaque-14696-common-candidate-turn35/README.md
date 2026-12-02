# 0x14696 common continuation — static candidate

Reference: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, mapped at 0x8000. Source: `src/native/receive/ota_dispatch_1467a.inc`. `probe.py` pins both and `candidate.c` before and after its checks. This is a standalone candidate, not a source replacement or equivalence proof.

Independent field transcription from the reference bytes (compressed register fields encode x8 plus the 3-bit field; stack compressed forms implicitly use x2):

| PC | file bytes | fields and effect |
|---|---|---|
| 14696 | 16 47 | C.LWSP: rd bits 11:7 = 14, immediate bits 12,6:4,3:2 give 68; x14 = little-endian word at x2+68 |
| 14698 | b7 06 fc ff | LUI: rd bits 11:7 = 13, upper immediate fffc0; x13 = fffc0000 |
| 1469c | 93 86 f6 0f | ADDI: rd=13, rs1=13, signed immediate 255; x13 = fffc00ff |
| 146a0 | 75 8f | C.AND: rd'/rs1'=6 => x14, rs2'=5 => x13; x14 &= x13 |
| 146a2 | a2 07 | C.SLLI: rd/rs1=15, shift bits = 8; x15 <<= 8 |
| 146a4 | d9 8f | C.OR: rd'/rs1'=7 => x15, rs2'=6 => x14; x15 |= x14 |
| 146a6 | be c2 | C.SWSP: rs2=15, immediate bits 8:7,12:9 give 68; store x15 at x2+68 |
| 146a8 | ef 80 3f e4 | JAL rd=1, signed displacement -29118 to d4ea; **not executed by candidate** |

For any incoming x15, define W as frame[68..71] assembled little-endian; output x13=0xfffc00ff, x14=W & x13, x15=(input x15 << 8) | x14, modulo 2^32, and frame[68..71] receives x15 in little-endian order. x2 and all other registers are unchanged; incoming x13/x14 are overwritten. No branch, prior slot, or callee result is assumed. The state struct explicitly supplies x15 and returns all modified registers; unchanged registers remain with the caller. Four memory bytes, not two, are involved.

The interface assumes a valid disjoint state object and frame object of at least 72 bytes, writable bytes 68..71, an aligned and non-wrapping target x2+68, ordinary nonconcurrent memory and no fault, MMIO, interrupt or asynchronous observer. C byte operations do not model word-access atomicity, access faults or alignment behavior. A `uint32_t` implementation and CHAR_BIT=8 are required; explicit bytes avoid host-endian dependence. No reachability or calling-convention claim is made.

C arithmetic: `uint32_t` may have rank below `int`. If `int` can represent all its values (which requires `UINT_MAX` greater than 0xffffffff), integer promotion can turn the original `s->a5 << 8` into a signed shift; for example with a 33-bit `int` and `UINT_MAX` of 2^33-1, sufficiently large inputs overflow `int` and have undefined behavior. If `UINT_MAX` is 0xffffffff, promotion cannot yield an `int` representing all uint32_t values, so the shift is unsigned. Casting to `uintmax_t` first ensures an unsigned left shift modulo its range; conversion to `uint32_t` then retains the low 32 bits even when uintmax_t is wider.

The other operations are safe under the same requirements: each byte assembly shift has value at most 255 << 24, representable even if promoted to signed `int` (such promotion implies `INT_MAX` can represent all uint32_t values); otherwise its left operand is unsigned. The ORs and AND operate on nonnegative values within 32 bits, with any signed promotions representable. The constant and assignments are representable, and the right shifts operate on nonnegative values whether promoted or unsigned. Conversions to unsigned char keep the low 8 bits. Array indices are within the stated object; there is no arithmetic on target addresses in C.

Run indexed Python on `probe.py`, normally and with `-O`. It compares the exact 18-byte window and following 4-byte call, source sequence and candidate structural restrictions, checks that precisely removing the uintmax_t cast is rejected independently of the pin, and rejects all 176 individual bit flips of those 22 actual bytes. SHA pins additionally guard all bytes of each input. Structural tests are syntactic checks plus exact candidate identity, not a C parser or semantic verification. Global `passed` is always false and exit is always 1; bounded checks only indicate these static guards passed. No C compilation/execution, target simulation, hardware or unindexed tools were used.
