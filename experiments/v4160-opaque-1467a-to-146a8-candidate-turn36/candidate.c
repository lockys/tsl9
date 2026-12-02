#include <limits.h>
#include <stdint.h>
#if CHAR_BIT != 8
#error Requires 8-bit bytes
#endif

/* Frame and state must be disjoint, valid ordinary objects. See README. */
struct registers_1467a {
    uint32_t x2, x13, x14, x15;
};

void candidate_1467a(struct registers_1467a *s, uint8_t frame[static 72])
{
    uint32_t a3 = frame[38];
    uint32_t a4 = 8;
    uint32_t a5 = 1;
    uint32_t w;
    if (a3 == a4) {
        a5 = frame[45];
        a4 = frame[44];
        a5 = (uint32_t)((uintmax_t)a5 << 8) | a4;
        a5 &= UINT32_C(1023);
    }
    w = (uint32_t)frame[68];
    w |= (uint32_t)((uintmax_t)frame[69] << 8);
    w |= (uint32_t)((uintmax_t)frame[70] << 16);
    w |= (uint32_t)((uintmax_t)frame[71] << 24);
    a3 = UINT32_C(0xfffc00ff);
    a4 = w & a3;
    a5 = (uint32_t)((uintmax_t)a5 << 8) | a4;
    frame[68] = (uint8_t)a5;
    frame[69] = (uint8_t)((uintmax_t)a5 >> 8);
    frame[70] = (uint8_t)((uintmax_t)a5 >> 16);
    frame[71] = (uint8_t)((uintmax_t)a5 >> 24);
    s->x13 = a3;
    s->x14 = a4;
    s->x15 = a5;
}
