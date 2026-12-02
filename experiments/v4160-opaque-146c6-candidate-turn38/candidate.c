#include <stdint.h>
#include <limits.h>
#if CHAR_BIT != 8
#error "Requires 8-bit bytes"
#endif

/* frame is ordinary accessible memory, at least 76 bytes, disjoint from result.
   It represents memory immediately after the unknown d472 call; the target
   addresses sp+68 and sp+72 must be 4-byte aligned and not wrap. */
struct result_146c6 { uint32_t x10, x14, x15; };
struct result_146c6 candidate_146c6(unsigned char frame[static 76], uint32_t return_x10)
{
    uint32_t x10 = return_x10;
    uint32_t x15 = (uint32_t)((uintmax_t)frame[68] | (uintmax_t)frame[69] << 8 | (uintmax_t)frame[70] << 16 | (uintmax_t)frame[71] << 24);
    uint32_t x14 = (uint32_t)((uintmax_t)x10 << 30);
    x10 = (uint32_t)((uintmax_t)x10 >> 2);
    x15 = (uint32_t)((uintmax_t)x15 << 2);
    x15 = (uint32_t)((uintmax_t)x15 >> 2);
    x15 = (uint32_t)((uintmax_t)x15 | (uintmax_t)x14);
    frame[68] = (unsigned char)x15;
    frame[69] = (unsigned char)((uintmax_t)x15 >> 8);
    frame[70] = (unsigned char)((uintmax_t)x15 >> 16);
    frame[71] = (unsigned char)((uintmax_t)x15 >> 24);
    x15 = (uint32_t)((uintmax_t)frame[72] | (uintmax_t)frame[73] << 8 | (uintmax_t)frame[74] << 16 | (uintmax_t)frame[75] << 24);
    x10 = (uint32_t)((uintmax_t)x10 & 127u);
    x15 = (uint32_t)((uintmax_t)x15 & UINT32_C(0xffffff80));
    x10 = (uint32_t)((uintmax_t)x10 | (uintmax_t)x15);
    frame[72] = (unsigned char)x10;
    frame[73] = (unsigned char)((uintmax_t)x10 >> 8);
    frame[74] = (unsigned char)((uintmax_t)x10 >> 16);
    frame[75] = (unsigned char)((uintmax_t)x10 >> 24);
    return (struct result_146c6){ x10, x14, x15 };
}
