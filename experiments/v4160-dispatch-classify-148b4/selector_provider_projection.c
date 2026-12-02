#include <stdint.h>
/* Synthetic projection at 0x14800 and 0x14848..0x1491a. The three other
 * selector destinations are returned as boundaries. Provider callbacks may
 * modify synthetic memory and return s2/s3. Stable s0/sp, successful accesses
 * and normal callbacks are assumptions, not firmware ABI or device evidence. */
#ifdef __cplusplus
extern "C" {
#endif
typedef uint16_t (*read_half)(void *,uint32_t);
typedef void (*write_half)(void *,uint32_t,uint16_t);
typedef uint32_t (*read_word)(void *,uint32_t);
typedef void (*provider_call)(void *,uint32_t,uint32_t,uint32_t,uint32_t,
                              uint32_t,uint32_t *,uint32_t *);
int classify_loop(uint32_t,uint32_t,uint32_t,uint32_t,read_half,write_half,void *,uint32_t *);
__declspec(dllexport) uint32_t selector_provider_after_read(uint32_t value,uint32_t s0,
    uint32_t sp,uint32_t s2,uint32_t cap,read_half read16,write_half write16,
    read_word read32,provider_call provider,void *ctx,uint32_t out[8])
{
    uint32_t s3=0x40000u, target, bound;
    unsigned i;
    for (i=0;i<8;i++) out[i]=0;
    out[0]=value;
    if (value==0u) return 0x14812u;
    if (value==4096u) return 0x1482eu;
    if (value==8192u) return 0x14838u;
    target=read32(ctx,s3+72u)&~1u;
    provider(ctx,target,0x1485au,sp+48u,0u,112u,&s2,&s3);
    target=read32(ctx,s3+72u)&~1u;
    provider(ctx,target,0x14866u,sp+24u,0u,12u,&s2,&s3);
    target=read32(ctx,s3+72u)&~1u;
    s2=(s2-2u)<<16;
    provider(ctx,target,0x14876u,sp+36u,0u,12u,&s2,&s3);
    bound=s2>>17;
    out[1]=bound;
    out[7]=s3;
    return classify_loop(sp,s0,bound,cap,read16,write16,ctx,out+2)
        ? 0x1488eu : 0x14892u;
}
__declspec(dllexport) uint32_t selector_provider(uint32_t s0,uint32_t sp,uint32_t s2,
    uint32_t cap,read_half read16,write_half write16,read_word read32,
    provider_call provider,void *ctx,uint32_t out[8])
{
    uint32_t value=read16(ctx,s0+2u);
    return selector_provider_after_read(value,s0,sp,s2,cap,read16,write16,
                                        read32,provider,ctx,out);
}
#ifdef __cplusplus
}
#endif
