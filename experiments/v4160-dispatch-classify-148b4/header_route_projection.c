#include <stdint.h>
/* Synthetic projection of 0x14486..0x14498 and 0x147e4..0x14800 only.
 * Branch to 0x147e4 is followed here; all other destinations are boundaries.
 * read8/call must return normally; call explicitly supplies the tracked
 * post-call state. Other registers, faults, device memory, interrupts and
 * reachability are not modeled. This is not the firmware calling convention. */
#ifdef __cplusplus
extern "C" {
#endif
struct tracked { uint32_t s0,s1,s2,sp,a0,a1; };
typedef uint8_t (*read_byte)(void *,uint32_t);
typedef void (*direct_call)(void *,uint32_t,uint32_t,struct tracked *);
__declspec(dllexport) uint32_t route_header(uint32_t command, struct tracked *r,
    read_byte read8, direct_call call, void *ctx)
{
    uint32_t first;
    if (command != 192u) return 0x14098u;
    first=read8(ctx,r->s0);
    if (r->s2 == 1u) return 0x14498u;
    if (first != 255u) return 0x1491au;
    if (read8(ctx,r->s0+1u) != 255u) return 0x1491au;
    r->a0=r->s1;
    r->a1=2u;
    call(ctx,0x13ba6u,0x147fcu,r);
    call(ctx,0x1070au,0x14800u,r);
    return 0x14800u;
}
#ifdef __cplusplus
}
#endif
