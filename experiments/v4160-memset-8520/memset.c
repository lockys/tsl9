/* Readable C for original v4.1.60 0x8520..0x85C8 (image base 0x8000): a standard memset.
 * a0=dst (returned unchanged), a1=fill byte, a2=count. The original aligns dst to 16 via an unrolled byte
 * store ladder entered through a computed jump (jr/jalr into the sb sequence at 0x855A..0x8592), stores
 * 16 bytes per iteration with word stores, and finishes the remaining 0..15 bytes through the same ladder.
 * The linear listing is misaligned here by a 2-byte pad at 0x851E; see resync.asm. */
#include <stdint.h>
#include <stddef.h>

void *memset_8520(void *dst, int c, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    uint8_t b = (uint8_t)c;
    while (n > 15u && ((uintptr_t)p & 15u)) { *p++ = b; n--; }      /* head, up to 15 bytes */
    if (n > 15u) {
        uint32_t w = b * 0x01010101u;                                  /* replicate byte (only if b != 0) */
        uint32_t *q = (uint32_t *)p;
        size_t blocks = n >> 4;
        while (blocks--) { q[0] = w; q[1] = w; q[2] = w; q[3] = w; q += 4; }
        p = (uint8_t *)q; n &= 15u;
    }
    while (n--) *p++ = b;                                              /* tail, 0..15 bytes (also n <= 15 total) */
    return dst;
}
