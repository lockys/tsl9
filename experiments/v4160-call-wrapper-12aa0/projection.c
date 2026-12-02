#include <stdint.h>
/* Local wrapper model, NOT its firmware ABI. Memory callbacks model successful
 * ordinary little-endian word accesses. The 0x1070a callback can mutate shared
 * memory, including saved argument and return address. Its non-memory register
 * effects are not modeled; sp is assumed stable across the call. Stop at the
 * subsequent tail jump, without executing the selected target. */
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*read_word)(void *,uint32_t);
typedef void (*write_word)(void *,uint32_t,uint32_t);
typedef void (*call_boundary)(void *,uint32_t,uint32_t,uint32_t,uint32_t);
struct result { uint32_t pc,sp,ra,a0; };
__declspec(dllexport) void wrapper_12aa0(uint32_t sp,uint32_t ra,uint32_t a0,
    read_word read32,write_word write32,call_boundary call,void *ctx,struct result *out)
{
    sp-=32u;
    write32(ctx,sp+12u,a0);
    write32(ctx,sp+28u,ra);
    call(ctx,0x1070au,0x12aaau,sp,a0);
    a0=read32(ctx,sp+12u);
    ra=read32(ctx,sp+28u);
    sp+=32u;
    out->pc=a0?0x16dacu:0x129c4u;
    out->sp=sp; out->ra=ra; out->a0=a0;
}
#ifdef __cplusplus
}
#endif
