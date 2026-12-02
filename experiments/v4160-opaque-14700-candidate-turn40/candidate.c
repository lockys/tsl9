#include <stdint.h>
#include <limits.h>
#if CHAR_BIT != 8
#error "requires 8-bit bytes"
#endif
/* slot is an ordinary valid aligned uint32_t object, not volatile or MMIO.
   The by-value return input cannot alias slot. No concurrent access or faults. */
struct outputs { uint32_t x10, x14, x15; };
struct outputs candidate(uint32_t d4e0_return, uint32_t *slot)
{
    struct outputs out;
    uint32_t old = *slot;
    out.x15 = (uint32_t)(((uintmax_t)(d4e0_return & UINT32_C(127)) << 7) & UINT32_MAX);
    out.x14 = UINT32_C(0xffffc07f);
    out.x10 = (old & out.x14) | out.x15;
    *slot = out.x10;
    return out;
}
