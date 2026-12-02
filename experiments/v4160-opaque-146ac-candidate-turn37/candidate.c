#include <limits.h>
#include <stdint.h>

#if CHAR_BIT != 8
#error "requires 8-bit bytes"
#endif

/* Ordinary nonvolatile stack, at least 72 bytes, not aliasing the result.
   Entry follows d4ea; result describes x10, x14 and x15 before d472.
   All other registers are unchanged by this modeled interval. */
struct candidate_146ac_result { uint32_t x10, x14, x15; };

struct candidate_146ac_result candidate_146ac(unsigned char stack[static 72], uint32_t d4ea_a0)
{
    uint32_t a0 = (uint32_t)((uintmax_t)d4ea_a0 & UINT32_C(1023));
    uint32_t a5 = (uint32_t)((uintmax_t)a0 << 18);
    uint32_t word = (uint32_t)stack[68];
    word |= (uint32_t)((uintmax_t)stack[69] << 8);
    word |= (uint32_t)((uintmax_t)stack[70] << 16);
    word |= (uint32_t)((uintmax_t)stack[71] << 24);
    uint32_t a4 = UINT32_C(0xf003ffff);
    word &= a4;
    a0 = word | a5;
    stack[68] = (unsigned char)a0;
    stack[69] = (unsigned char)((uintmax_t)a0 >> 8);
    stack[70] = (unsigned char)((uintmax_t)a0 >> 16);
    stack[71] = (unsigned char)((uintmax_t)a0 >> 24);
    struct candidate_146ac_result result = { a0, a4, a5 };
    return result;
}
