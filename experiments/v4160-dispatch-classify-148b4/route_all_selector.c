#include <stdint.h>
/* Diagnostic composition, not firmware ABI. All calls and memory accesses
 * must return normally; callback output supplies tracked post-call state.
 * r is the header boundary snapshot, not the final CPU register state. On an
 * early exit special_regs is untouched. On default selector paths it is an
 * input snapshot; the default loop's final registers are not tracked here. */
#ifdef __cplusplus
extern "C" {
#endif
struct tracked_all { uint32_t s0,s1,s2,sp,a0,a1,a2; };
struct special_regs { uint32_t a0,a1,a2; };
typedef uint8_t (*read_byte)(void *,uint32_t);
typedef uint16_t (*read_half)(void *,uint32_t);
typedef void (*write_half)(void *,uint32_t,uint16_t);
typedef uint32_t (*read_word)(void *,uint32_t);
typedef void (*direct_call)(void *,uint32_t,uint32_t,struct tracked_all *);
typedef void (*special_call)(void *,uint32_t,uint32_t,struct special_regs *);
typedef void (*provider_call)(void *,uint32_t,uint32_t,uint32_t,uint32_t,
                              uint32_t,uint32_t *,uint32_t *);
uint32_t all_selector(uint32_t,uint32_t,uint32_t,uint32_t,struct special_regs *,
    read_half,write_half,read_word,special_call,provider_call,void *,uint32_t *);
__declspec(dllexport) uint32_t route_all_selector(uint32_t command,struct tracked_all *r,
    struct special_regs *special_regs,uint32_t cap,read_byte read8,read_half read16,
    write_half write16,read_word read32,direct_call direct,special_call special,
    provider_call provider,void *ctx,uint32_t out[8])
{
    unsigned i; uint32_t first;
    for(i=0;i<8;i++) out[i]=0;
    if(command!=192u) return 0x14098u;
    first=read8(ctx,r->s0);
    if(r->s2==1u) return 0x14498u;
    if(first!=255u) return 0x1491au;
    if(read8(ctx,r->s0+1u)!=255u) return 0x1491au;
    r->a0=r->s1; r->a1=2u;
    direct(ctx,0x13ba6u,0x147fcu,r);
    direct(ctx,0x1070au,0x14800u,r);
    special_regs->a0=r->a0; special_regs->a1=r->a1; special_regs->a2=r->a2;
    return all_selector(r->s0,r->sp,r->s2,cap,special_regs,read16,write16,
                        read32,special,provider,ctx,out);
}
#ifdef __cplusplus
}
#endif
