#include <stdint.h>
/* Event projection, not firmware ABI. Each callback models an external call
 * returning with unchanged sp, but may alter the tracked argument registers and
 * any synthetic memory. Stop before executing the last tail target. */
#ifdef __cplusplus
extern "C" {
#endif
struct regs { uint32_t a0,a1,a2; };
struct result { uint32_t pc,sp,ra,a0,a1,a2; };
typedef uint32_t (*read_word)(void *,uint32_t);
typedef void (*write_word)(void *,uint32_t,uint32_t);
typedef void (*call_boundary)(void *,uint32_t,uint32_t,uint32_t,struct regs *);
__declspec(dllexport) void wrapper_1070a(uint32_t sp,uint32_t ra,struct regs *r,
    read_word read32,write_word write32,call_boundary call,void *ctx,struct result *out)
{
    uint32_t target;
    sp-=16u;
    write32(ctx,sp+12u,ra);
    call(ctx,0x10032u,0x10712u,sp,r);
    r->a0=0u;
    call(ctx,0x1061cu,0x10718u,sp,r);
    target=read32(ctx,0x40048u)&~1u;
    r->a2=12u; r->a1=0u; r->a0=0x2000bfb8u;
    call(ctx,target,0x1072cu,sp,r);
    call(ctx,0x9af0u,0x10730u,sp,r);
    r->a0=0x9b36u;
    call(ctx,0x90b0u,0x1073cu,sp,r);
    ra=read32(ctx,sp+12u);
    r->a0=0x107c0u;
    sp+=16u;
    out->pc=0x90b0u; out->sp=sp; out->ra=ra;
    out->a0=r->a0; out->a1=r->a1; out->a2=r->a2;
}
#ifdef __cplusplus
}
#endif
