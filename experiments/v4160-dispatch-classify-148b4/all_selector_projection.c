#include <stdint.h>
/* Local selector composition. The halfword is read exactly once. `r` is
 * tracked only for the three special paths; for the default path it is an
 * unchanged input snapshot, not the resulting CPU state. All callback,
 * successful-access, frame and reachability limitations of both submodels
 * apply. This is a diagnostic projection, not firmware ABI. */
#ifdef __cplusplus
extern "C" {
#endif
struct special_regs { uint32_t a0,a1,a2; };
typedef uint16_t (*read_half)(void *,uint32_t);
typedef void (*write_half)(void *,uint32_t,uint16_t);
typedef uint32_t (*read_word)(void *,uint32_t);
typedef void (*special_call)(void *,uint32_t,uint32_t,struct special_regs *);
typedef void (*provider_call)(void *,uint32_t,uint32_t,uint32_t,uint32_t,
                              uint32_t,uint32_t *,uint32_t *);
uint32_t special_selector(uint32_t,struct special_regs *,special_call,void *);
uint32_t selector_provider_after_read(uint32_t,uint32_t,uint32_t,uint32_t,uint32_t,
    read_half,write_half,read_word,provider_call,void *,uint32_t *);
__declspec(dllexport) uint32_t all_selector(uint32_t s0,uint32_t sp,uint32_t s2,
    uint32_t cap,struct special_regs *r,read_half read16,write_half write16,
    read_word read32,special_call special,provider_call provider,void *ctx,uint32_t out[8])
{
    unsigned i; uint32_t value=read16(ctx,s0+2u);
    for (i=0;i<8;i++) out[i]=0;
    out[0]=value;
    if (value==0u || value==0x1000u || value==0x2000u)
        return special_selector(value,r,special,ctx);
    return selector_provider_after_read(value,s0,sp,s2,cap,read16,write16,read32,provider,ctx,out);
}
#ifdef __cplusplus
}
#endif
