#include <stdint.h>
#include <limits.h>

#if CHAR_BIT != 8
#error "requires 8-bit bytes"
#endif

/* Ordinary, aligned uint32_t memory; not MMIO. The load precedes the store.
 * slot must point to a valid object and must not alias the returned struct. */
struct outputs { uint32_t x10, x14, x15; };
struct outputs candidate(uint32_t d322_return, uint32_t *slot)
{
    struct outputs out;
    uint32_t old = *slot;
    out.x15 = (uint32_t)(((uintmax_t)(d322_return & UINT32_C(3)) << 28) & UINT32_MAX);
    out.x14 = UINT32_C(0xcfffffff);
    out.x10 = (old & out.x14) | out.x15;
    *slot = out.x10;
    return out;
}
