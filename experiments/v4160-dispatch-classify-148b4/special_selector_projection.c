#include <stdint.h>
/* Local 0x14812/0x1482e/0x14838 control flow. Callback models normal
 * provider returns and their a0/a1/a2 effects; it is not a firmware ABI.
 * All other register, memory, trap and reachability effects are unknown. */
#ifdef __cplusplus
extern "C" {
#endif
struct special_regs { uint32_t a0,a1,a2; };
typedef void (*special_call)(void *,uint32_t,uint32_t,struct special_regs *);
__declspec(dllexport) uint32_t special_selector(uint32_t value,struct special_regs *r,
                                              special_call call,void *ctx)
{
    if (value==0u) {
        r->a0=0u; call(ctx,0x12a6eu,0x14818u,r);
        r->a0=1u; call(ctx,0x12aa0u,0x1481eu,r);
        r->a0=2u; call(ctx,0x12aa0u,0x14824u,r);
    } else if (value==0x1000u) {
        r->a0=1u; call(ctx,0x12a6eu,0x14834u,r);
        r->a0=0u; call(ctx,0x12aa0u,0x1481eu,r);
        r->a0=2u; call(ctx,0x12aa0u,0x14824u,r);
    } else if (value==0x2000u) {
        r->a0=2u; call(ctx,0x12a6eu,0x1483eu,r);
        r->a0=0u; call(ctx,0x12aa0u,0x14844u,r);
        r->a0=1u; call(ctx,0x12aa0u,0x14824u,r);
    } else return 0x14848u;
    r->a2=1u; r->a1=188u;
    return 0x1411au;
}
#ifdef __cplusplus
}
#endif
