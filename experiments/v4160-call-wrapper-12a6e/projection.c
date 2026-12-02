#include <stdint.h>
/* Host event projection only: word and byte accesses must succeed; each call
 * returns with sp unchanged. Callbacks may mutate any synthetic memory and
 * supply the returning a0. This is not the original firmware ABI. */
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*read_word)(void *,uint32_t);
typedef void (*write_value)(void *,uint32_t,uint32_t,uint32_t);
typedef uint32_t (*call_boundary)(void *,uint32_t,uint32_t,uint32_t,uint32_t);
struct result { uint32_t pc,sp,ra,a0; };
__declspec(dllexport) void wrapper_12a6e(uint32_t sp,uint32_t ra,uint32_t a0,
    read_word read32,write_value write,call_boundary call,void *ctx,struct result *out)
{
    sp-=64u;
    write(ctx,sp+12u,a0,4u);
    write(ctx,sp+60u,ra,4u);
    (void)call(ctx,0x1070au,0x12a78u,sp,a0);
    a0=read32(ctx,sp+12u);
    if (a0==0u) {
        write(ctx,sp+40u,0u,4u);
        write(ctx,sp+40u,1u,1u);
        a0=sp+28u;
        write(ctx,sp+28u,0u,4u);
        write(ctx,sp+32u,0u,4u);
        write(ctx,sp+36u,0u,4u);
        write(ctx,sp+44u,1u,4u);
        a0=call(ctx,0x18ba2u,0x12a94u,sp,a0);
    } else {
        a0=call(ctx,0x16c72u,0x12a9eu,sp,a0);
    }
    ra=read32(ctx,sp+60u);
    sp+=64u;
    out->pc=ra&~1u; out->sp=sp; out->ra=ra; out->a0=a0;
}
#ifdef __cplusplus
}
#endif
