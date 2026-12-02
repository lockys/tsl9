#include <limits.h>
#include <stdint.h>
#if CHAR_BIT != 8
#error "requires 8-bit bytes"
#endif

struct return_contract { uint32_t x1, x8, x9, x18, x19, sp, target; };

static uint32_t word_le(const unsigned char *p)
{
    return (uint32_t)((uintmax_t)p[0] | ((uintmax_t)p[1] << 8) |
                      ((uintmax_t)p[2] << 16) | ((uintmax_t)p[3] << 24));
}

struct return_contract return_14098(const unsigned char frame[192], uint32_t sp)
{
    struct return_contract r;
    r.x1 = word_le(frame + 188);
    r.x8 = word_le(frame + 184);
    r.x9 = word_le(frame + 180);
    r.x18 = word_le(frame + 176);
    r.x19 = word_le(frame + 172);
    r.sp = (uint32_t)((uintmax_t)sp + 192);
    r.target = r.x1 & UINT32_C(0xfffffffe);
    return r;
}
