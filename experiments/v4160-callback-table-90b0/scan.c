#include <stdint.h>
/* 0x9110 continuation after the first mismatching table word. */
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*load32)(void *,uint32_t);
struct scan_result { uint32_t pc,sp,ra,s0,s1,a0,a4,a5; };
__declspec(dllexport) void scan_9110(uint32_t sp,uint32_t ra,uint32_t s0,
 uint32_t s1,uint32_t a0,uint32_t a4,uint32_t a5,
 load32 load,void *ctx,struct scan_result *out)
{
    for (;;) {
        s0+=1u; a5+=12u;
        if (s0==a4) {
            ra=load(ctx,sp+12u); s0=load(ctx,sp+8u); s1=load(ctx,sp+4u);
            a0=1u; sp+=16u; out->pc=ra & ~1u; break;
        }
        if (load(ctx,a5+4u)==a0) { out->pc=0x90ccu; break; }
    }
    out->sp=sp; out->ra=ra; out->s0=s0; out->s1=s1;
    out->a0=a0; out->a4=a4; out->a5=a5;
}
#ifdef __cplusplus
}
#endif
