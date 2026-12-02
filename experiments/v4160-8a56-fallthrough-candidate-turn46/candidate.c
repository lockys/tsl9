#include <limits.h>
#include <stdint.h>

#if CHAR_BIT != 8
#error This model requires 8-bit bytes
#endif

struct fallthrough_result { uint32_t sp, x8, x9, x18, x19, x14; };

/* frame points to 32 writable bytes representing [new sp,new sp+32).
 * Plain memory only, no MMIO/volatile; frame and result do not overlap.
 * Target new sp and GP+150 are respectively 4- and 2-byte aligned;
 * target frame range and GP halfword do not wrap or overlap. The caller
 * supplies the GP halfword value at the time after the five stores.
 * All pointers designate valid objects for their complete accessed ranges. */
struct fallthrough_result fallthrough(uint8_t frame[32], uint32_t sp,
    uint32_t x1, uint32_t x8, uint32_t x9, uint32_t x18, uint32_t x19,
    uint32_t x10, uint32_t x11, uint32_t x12, uint32_t x13, uint16_t gp_halfword)
{
    const uint32_t values[5] = {x8, x9, x18, x19, x1};
    const unsigned offsets[5] = {24, 20, 16, 12, 28};
    struct fallthrough_result out;
    unsigned i, j;
    out.sp = (uint32_t)((uintmax_t)sp - (uintmax_t)32);
    for (i = 0; i < 5; ++i)
        for (j = 0; j < 4; ++j)
            frame[offsets[i] + j] = (uint8_t)(((uintmax_t)values[i] >> (j * 8)) & (uintmax_t)255);
    out.x14 = gp_halfword;
    out.x18 = x10;
    out.x8 = x13;
    out.x9 = x12;
    out.x19 = x11;
    return out;
}
